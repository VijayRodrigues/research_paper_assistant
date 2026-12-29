import json
from pathlib import Path
from src.evaluation_runner import run_evaluation

def main():
    data=Path('evaluation/dataset.json')
    results=run_evaluation(data, lambda q: [])
    Path('evaluation/results/retrieval_results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    print('Saved evaluation/results/retrieval_results.json')
if __name__=='__main__': main()
