def chunk_pages(pages,document_id,chunk_size=500,overlap=100):
    words=[(w,p['page']) for p in pages for w in p['text'].split()]; out=[]; step=chunk_size-overlap
    for start in range(0,len(words),step):
        part=words[start:start+chunk_size]
        if not part: break
        out.append({'id':f'{document_id}-{start:08d}','text':' '.join(w for w,_ in part),'metadata':{'document_id':document_id,'page':part[0][1],'end_page':part[-1][1]}})
        if start+chunk_size>=len(words): break
    return out
