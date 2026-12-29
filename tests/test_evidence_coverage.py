from src.grounding import evidence_coverage
def test_coverage_counts_cited_source_sentence():
 hits=[{'text':'Pre-training uses masked language modeling.', 'metadata':{'filename':'bert.pdf','page':13}}]
 result=evidence_coverage('Pre-training uses masked language modeling [bert.pdf p.13].',hits)
 assert result['document_grounded_percent']==100
def test_coverage_labels_uncited_addition_as_augmented():
 hits=[{'text':'Pre-training uses masked language modeling.', 'metadata':{'filename':'bert.pdf','page':13}}]
 result=evidence_coverage('Pre-training uses masked language modeling [bert.pdf p.13]. Mars has oceans.',hits)
 assert result['model_augmented_percent']>0
