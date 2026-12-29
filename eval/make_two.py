"""Lists the MEDISEG photos that show exactly two pills: python eval/make_two.py path/to/MEDISEG"""
import json,cv2,numpy as np,collections,sys
B=sys.argv[1].rstrip('/')+'/'; out=[]
for d in ('32pills','3pills'):
    j=json.load(open(B+d+'/annotations.json')); im={i['id']:i for i in j['images']}; by=collections.defaultdict(list)
    for a in j['annotations']: by[a['image_id']].append(a)
    seen=set()
    for i,L in by.items():
        if len(L)!=2 or not all(a['segmentation'] for a in L): continue
        f=im[i]['file_name']; base=f.split('_jpg')[0]; h,w=im[i]['height'],im[i]['width']
        A=[]
        for a in L: m=np.zeros((h,w),np.uint8); cv2.fillPoly(m,[np.array(s,np.float32).reshape(-1,2).round().astype(int) for s in a['segmentation']],1); A.append(m)
        ar=[int(m.sum()) for m in A]
        if base in seen or min(ar)<250 or (A[0]&A[1]).sum(): continue
        if any(m[[0,-1]].any() or m[:,[0,-1]].any() for m in A): continue
        seen.add(base); out.append(dict(file=B+d+'/images/'+f,area=ar,w=w,h=h,seg=[a['segmentation'] for a in L]))
print(len(out),collections.Counter((o['w'],o['h']) for o in out).most_common(4), np.percentile([min(o['area'])/(o['w']*o['h']) for o in out],[5,50,95])); json.dump(out,open('two.json','w'))
