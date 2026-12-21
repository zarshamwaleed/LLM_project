# Rebuild everything after data collection: clean -> split -> tokenizer -> encode -> analysis -> data card -> report.
# Usage (from the project root):  powershell -ExecutionPolicy Bypass -File run_pipeline.ps1
$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
$py = ".\.venv\Scripts\python.exe"

function Step($name, [scriptblock]$cmd) {
    $t = Get-Date
    Write-Host "=== $name"
    & $cmd
    if ($LASTEXITCODE -ne 0) { throw "$name failed with exit code $LASTEXITCODE" }
    Write-Host ("    {0:N0} s" -f ((Get-Date) - $t).TotalSeconds)
}

Step "crawl evidence"      { & $py collect\scrape_stats.py }
Step "clean stage 1: voa"  { & $py clean\clean_sources.py voa }
# The other sources were cleaned once already (their stage-1 files are reused):
#   clean_sources.py wikisource | wikipedia | ufal --max-mb 300 | cc100 --max-mb 350
Step "clean stage 2: dedup + split" { & $py clean\build_splits.py }
Step "unit tests"          { & $py -m unittest tests.test_normalize tests.test_bpe }
Step "fast == reference on 1 MB" { & $py tests\compare_reference.py data\clean\train.txt --vocab-size 1257 }
Step "train tokenizer"     { & $py src\train_tokenizer.py data\clean\train.txt tokenizer\urdu_bpe.json --vocab-size 50000 }
Step "encode val"          { & $py src\encode_corpus.py tokenizer\urdu_bpe.json data\clean\val.txt data\clean\val.bin }
Step "encode train"        { & $py src\encode_corpus.py tokenizer\urdu_bpe.json data\clean\train.txt data\clean\train.bin }
Step "analysis (Part C)"   { & $py src\analyze_tokenizer.py tokenizer\urdu_bpe.json data\clean\test.txt }
Step "data card"           { & $py clean\make_data_card.py }
Step "report"              { & $py report\build_report.py }
