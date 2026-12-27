import os, onnx, numpy as np
from onnx import helper, numpy_helper, TensorProto
from onnxruntime.transformers.onnx_model import OnnxModel
om = OnnxModel(onnx.load('C:/LLM_work/onnx_full/model.onnx'))
om.convert_float_to_float16(keep_io_types=True)
m = om.model; g = m.graph
fixed = 0; norm_tensors = set(); new_nodes = []
prefixes = sorted({n.name.rsplit('/', 1)[0] for n in g.node if 'layernorm/' in n.name or n.name.startswith('/model/norm/')})
for pre in prefixes:
    grp = [n for n in g.node if n.name.rsplit('/', 1)[0] == pre]
    for n in grp:
        norm_tensors.update(n.output)
        last = n.name.split('/')[-1]
        if n.op_type == 'Cast' and last == 'Cast':
            f32 = n.output[0] + '_f32'
            new_nodes.append((n, helper.make_node('Cast', [n.input[0]], [f32], to=TensorProto.FLOAT, name=n.name + '_f32')))
            for c in grp:
                if c.op_type in ('Pow', 'Mul') and c.name.split('/')[-1] in ('Pow', 'Mul'):
                    for k, x in enumerate(c.input):
                        if x == n.output[0]: c.input[k] = f32; fixed += 1
        elif n.op_type == 'Cast' and last == 'Cast_1':
            for a in n.attribute:
                if a.name == 'to': a.i = TensorProto.FLOAT16
        elif n.op_type == 'Constant' and last in ('Constant', 'Constant_2', 'Constant_3'):
            for a in n.attribute:
                if a.name == 'value' and a.t.data_type == TensorProto.FLOAT16:
                    a.t.CopyFrom(numpy_helper.from_array(numpy_helper.to_array(a.t).astype(np.float32), a.t.name)); fixed += 1
for after, nn in new_nodes:
    g.node.insert(list(g.node).index(after) + 1, nn)
keep = [v for v in g.value_info if v.name not in norm_tensors]
del g.value_info[:]; g.value_info.extend(keep)
print('patched', fixed)
inits = {i.name: i for i in g.initializer}
gn = [n for n in g.node if n.op_type == 'Gather' and n.input[0] in inits and inits[n.input[0]].dims[0] > 100000][0]
lm = [n for n in g.node if n.op_type == 'MatMul' and 'lm_head' in n.name][0]
E, W = inits[gn.input[0]], inits[lm.input[1]]
assert np.array_equal(numpy_helper.to_array(E), numpy_helper.to_array(W).T)
o = gn.output[0]; gn.input[0] = lm.input[1]; gn.output[0] = o + '_T'
for a in list(gn.attribute):
    if a.name == 'axis': gn.attribute.remove(a)
gn.attribute.append(helper.make_attribute('axis', 1))
g.node.insert(list(g.node).index(gn) + 1, helper.make_node('Transpose', [o + '_T'], [o], perm=[1, 2, 0], name=gn.name + '_T'))
g.initializer.remove(E)
onnx.save_model(m, 'C:/LLM_work/onnx_S1/onnx/model_fp16.onnx')
print('size MB', os.path.getsize('C:/LLM_work/onnx_S1/onnx/model_fp16.onnx') / 1e6)
