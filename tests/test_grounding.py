from src.grounding import requested_terms,assess_evidence,validate_grounded_answer

def hit(text='The Transformer uses attention.'):
    return [{'text':text,'metadata':{'filename':'attention.pdf','page':1}}]
def test_instruction_words_are_not_missing_concepts():
    assert requested_terms('Compare and Explain Transformer with BERT')==['BERT','Transformer']
def test_genuine_missing_concept_detected():
    result=assess_evidence('Compare Transformer with BERT',hit())
    assert result['supported_terms']==['Transformer']
    assert result['missing_terms']==['BERT']
def test_mixed_question_reports_supported_and_missing():
    result=assess_evidence('Explain Transformer and BERT',hit())
    assert result['supported_terms']==['Transformer'] and result['missing_terms']==['BERT']
def test_fully_unsupported_question():
    result=assess_evidence('Explain BERT',hit())
    assert result['sufficient'] is False and result['missing_terms']==['BERT']
def test_fabricated_citation_invalid():
    assert not validate_grounded_answer('Claim [bert.pdf p.4].',hit())['valid']
def test_uncited_claim_invalid():
    assert not validate_grounded_answer('The architecture differs.',hit())['valid']
def test_supported_cited_answer_valid():
    assert validate_grounded_answer('The result is reported [attention.pdf p.1].',hit())['valid']

def test_mixed_answer_preserves_supported_cited_sentences():
    from src.grounding import partial_answer
    sources=hit('The Transformer has an encoder and decoder.')
    answer='The Transformer has an encoder and decoder [attention.pdf p.1]. BERT has a different architecture [bert.pdf p.4].'
    result=partial_answer(answer,sources,['BERT'],['Transformer'])
    assert 'Transformer has an encoder and decoder' in result
    assert 'BERT has a different architecture' not in result
    assert 'BERT' in result and 'do not contain supporting evidence' in result

def test_refusal_fallback_extracts_supported_transformer_evidence():
    from src.grounding import partial_answer
    sources=[{'text':'The Transformer has an encoder and decoder. The encoder has six layers and self-attention.', 'metadata':{'filename':'attention_is_all_you_need.pdf','page':2}}]
    result=partial_answer('I cannot answer that.',sources,['BERT'],['Transformer'])
    assert 'encoder and decoder' in result
    assert 'six layers' in result
    assert '[attention_is_all_you_need.pdf p.2]' in result
    assert 'BERT' in result

def test_extractive_fallback_prioritizes_architecture_over_noise():
    from src.grounding import partial_answer
    sources=[
      {'text':'Attention Is All You Need. University affiliations and author information. We propose a new sequence transduction model.', 'metadata':{'filename':'attention_is_all_you_need.pdf','page':1}},
      {'text':'The encoder is composed of a stack of six identical layers. Each layer has multi-head self-attention and a feed-forward network. The decoder is also composed of six identical layers and uses masked self-attention and an additional attention over the encoder output.', 'metadata':{'filename':'attention_is_all_you_need.pdf','page':2}},
    ]
    result=partial_answer('I cannot answer that.',sources,['BERT'],['Transformer'])
    assert result.index('encoder is composed') < result.index('University affiliations') if 'University affiliations' in result else True
    assert 'six identical layers' in result and 'masked self-attention' in result
    assert '[attention_is_all_you_need.pdf p.2]' in result
    assert 'BERT' in result and 'additional attention over the encoder output' in result

def test_extractive_fallback_factual_sentences_are_cited():
    from src.grounding import partial_answer
    sources=[{'text':'The encoder has six layers. The decoder has six layers.', 'metadata':{'filename':'paper.pdf','page':2}}]
    result=partial_answer('refusal',sources,['BERT'],['Transformer'])
    assert '[paper.pdf p.2]' in result

def test_unrelated_question_is_insufficient():
    from src.grounding import assess_evidence,partial_answer
    sources=hit('The Transformer uses attention and encoder-decoder layers.')
    evidence=assess_evidence('What economic impact does climate change have on government healthcare expenditure in the European Union?',sources)
    assert evidence['relevant'] is False
    assert partial_answer('refusal',sources,evidence['missing_terms'],evidence['supported_terms'],evidence['relevant']).startswith('Insufficient evidence')
def test_partially_supported_transformer_question_remains_relevant():
    sources=hit('The Transformer uses attention and an encoder-decoder structure.')
    evidence=assess_evidence('Compare Transformer with BERT',sources)
    assert evidence['relevant'] is True and 'BERT' in evidence['missing_terms']

def test_instruction_word_give_is_not_a_missing_concept():
    assert 'Give' not in requested_terms('Give a detailed explanation of BERT')
