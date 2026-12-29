def precision_at_k(retrieved,relevant,k): return len(set(retrieved[:k])&set(relevant))/k
def recall_at_k(retrieved,relevant,k): return len(set(retrieved[:k])&set(relevant))/len(relevant) if relevant else 0.0
def reciprocal_rank(retrieved,relevant):
    for i,x in enumerate(retrieved,1):
        if x in relevant:return 1/i
    return 0.0
