import os, onnx
from onnxruntime.quantization import quantize_dynamic, QuantType
from onnxruntime.quantization.matmul_4bits_quantizer import MatMul4BitsQuantizer
src = 'C:/LLM_work/onnx_full/model.onnx'; d = 'C:/LLM_work/onnx_S1/onnx/'
m = onnx.load(src)
q = MatMul4BitsQuantizer(m, block_size=32, is_symmetric=False, accuracy_level=0)
q.process(); onnx.save_model(q.model.model, d + 'model_q4.onnx')
print('q4 asym', os.path.getsize(d + 'model_q4.onnx') / 1e6)
