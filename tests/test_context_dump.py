from src.grounding import is_context_dump

def test_retrieved_context_dump_is_detected():
 hits=[{'text':'BERT is trained in two stages. Pre-training uses unlabeled text.', 'metadata':{'filename':'bert.pdf','page':13}}]
 assert is_context_dump('BERT is trained in two stages. Pre-training uses unlabeled text. '+(' BERT text '*20),hits)
def test_natural_answer_is_not_context_dump():
 hits=[{'text':'BERT is trained in two stages. Pre-training uses unlabeled text.', 'metadata':{'filename':'bert.pdf','page':13}}]
 assert not is_context_dump('BERT has separate pre-training and fine-tuning stages [bert.pdf p.13].',hits)

def test_verbatim_passage_with_citations_is_rejected():
 from src.grounding import is_context_dump
 hits=[{'text':'The training loss is the sum of the mean masked LM likelihood and the mean next sentence prediction likelihood.', 'metadata':{'filename':'bert.pdf','page':14}}]
 answer=hits[0]['text']+' [bert.pdf p.14] '+hits[0]['text']
 assert is_context_dump(answer,hits)
