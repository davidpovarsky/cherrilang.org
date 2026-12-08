from pathlib import Path
import hashlib,json,struct,zlib,datetime,math
ROOT=Path('/mnt/development/projects/cherri-continuous-preview-title-label-wrap-11243ca6')
OUT=ROOT/'evidence/summary-visibility-diagnosis01'
def digest(path):
    data=path.read_bytes()
    return {'path':str(path),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
def decode_png(path):
    original=path.read_bytes()
    assert original[:8]==b'\x89PNG\r\n\x1a\n'
    position=8; chunks=[]; compressed=bytearray()
    while position<len(original):
        length=struct.unpack('>I',original[position:position+4])[0]
        kind=original[position+4:position+8]
        data=original[position+8:position+8+length]
        crc=struct.unpack('>I',original[position+8+length:position+12+length])[0]
        assert zlib.crc32(kind+data)&0xffffffff==crc
        chunks.append({'kind':kind.decode(),'bytes':length,'crcValid':True})
        if kind==b'IHDR':
            width,height,depth,color,compression,filter_method,interlace=struct.unpack('>IIBBBBB',data)
        elif kind==b'IDAT':
            compressed.extend(data)
        else:
            assert kind==b'IEND', 'Unexpected image or animation chunk'
        position+=12+length
    assert position==len(original)
    assert (depth,color,compression,filter_method,interlace)==(8,2,0,0,0)
    bpp=3;stride=width*bpp
    stream=zlib.decompress(compressed)
    assert len(stream)==height*(stride+1)
    prior=bytearray(stride);rows=[];filter_counts={}
    for y in range(height):
        start=y*(stride+1)
        method=stream[start]
        assert 0<=method<=4
        filter_counts[method]=filter_counts.get(method,0)+1
        row=bytearray(stream[start+1:start+1+stride])
        for x in range(stride):
            left=row[x-bpp] if x>=bpp else 0
            above=prior[x]
            upper_left=prior[x-bpp] if x>=bpp else 0
            if method==0:
                predictor=0
            elif method==1:
                predictor=left
            elif method==2:
                predictor=above
            elif method==3:
                predictor=(left+above)//2
            else:
                estimate=left+above-upper_left
                dl=abs(estimate-left);da=abs(estimate-above);dul=abs(estimate-upper_left)
                predictor=left if dl<=da and dl<=dul else above if da<=dul else upper_left
            row[x]=(row[x]+predictor)&255
        rows.append(bytes(row));prior=row
    return rows,{'width':width,'height':height,'color':'RGB8','interlace':0,
                 'chunks':chunks,'filterCounts':filter_counts}
SITE=Path('/mnt/development/projects/cherri-continuous-preview-title-site-11243ca6')
OUT=SITE/'evidence/summary-pixel-readback01'
specs=[
 ('baseline-rtl','baseline01','site-title-label-shortcuts-320-rtl.png','title-label/site-shortcuts-320-rtl','66da5ab0abe3e5b4d1ecbac00506b82f8a2b10ecddb8b59b36d0dad3453dcbd7','ea624c11ff487fe91b277dd90e40280ea78fbe4579d06fd03a9da353d420ae0a'),
 ('candidate-ltr','candidate01','site-title-label-shortcuts-320-ltr.png','title-label/site-shortcuts-320-ltr','3e1c9928ced03c8bd8b1c8e68f6969f3e20537663a48a52b6ed138a8d57cded0','9f75e856295c877fc256406b395f69ee1e41c7830dc8aa87615721d4c1cc40d9'),
 ('candidate-rtl','candidate01','site-title-label-shortcuts-320-rtl.png','title-label/site-shortcuts-320-rtl','844ee586ab9a5add71134af1909e58407f0b90c37150d9c10ae3de037862b9e1','9f75e856295c877fc256406b395f69ee1e41c7830dc8aa87615721d4c1cc40d9'),
 ('candidate-voice','candidate01','site-title-label-voice-390-rtl.png','title-label/site-voice-folder-labels-390-rtl','22d7cd4b9b4cd9056a7fe8f44c29d5a30bc0a539f166500543f0462f9f3c69bf','9f75e856295c877fc256406b395f69ee1e41c7830dc8aa87615721d4c1cc40d9')
]
records={}
for label,phase,filename,case_name,png_hash,result_hash in specs:
    png=SITE/'evidence'/phase/filename
    result=SITE/'evidence'/phase/'result.original.json'
    assert digest(png)['sha256']==png_hash
    assert digest(result)['sha256']==result_hash
    case=next(c for c in json.loads(result.read_text())['cases'] if c['name']==case_name)
    rows,format_info=decode_png(png)
    regions_out=[]
    for disclosure in case['disclosures']:
        assert disclosure['text']=='Action details' and disclosure['directSummaryCount']==1
        assert disclosure['visibleThroughAncestors'] and not disclosure['clipped']
        assert disclosure['display']=='list-item' and disclosure['listStyleType']=='disclosure-closed'
        rect=disclosure['textRects'][0];box=disclosure['box']
        left,right=40,180
        top,bottom=math.floor(rect['top'])-2,math.ceil(rect['bottom'])+2
        assert box['left']<=left<right<=box['right'] and box['top']<=top<bottom<=box['bottom']
        pixels=b''.join(rows[y][left*3:right*3] for y in range(top,bottom))
        dark=[]
        for y in range(top,bottom):
            for x in range(left,right):
                if max(rows[y][x*3:x*3+3])<100: dark.append((x-left,y-top))
        regions_out.append({'actionIndex':disclosure['index'],'text':disclosure['text'],'summaryBox':box,
                            'textRects':disclosure['textRects'],'region':[left,top,right,bottom],
                            'rgbBytes':len(pixels),'rgbSHA256':hashlib.sha256(pixels).hexdigest(),
                            'darkPixelCount':len(dark),
                            'darkMaskSHA256':hashlib.sha256(json.dumps(dark,separators=(',',':')).encode()).hexdigest(),
                            'hasMarkerInk':any(x<20 for x,y in dark),
                            'hasTextInk':any(x>=20 for x,y in dark)})
    records[label]={'png':digest(png),'result':digest(result),'format':format_info,'regions':regions_out}
comparisons=[]
for i,(ltr,rtl,base) in enumerate(zip(records['candidate-ltr']['regions'],records['candidate-rtl']['regions'],records['baseline-rtl']['regions'])):
    assert ltr['actionIndex']==rtl['actionIndex']==base['actionIndex']==i
    comparisons.append({'actionIndex':i,'candidateLTRAndRTLFullRGBEqual':ltr['rgbSHA256']==rtl['rgbSHA256'],
                        'candidateLTRAndRTLDarkMaskEqual':ltr['darkMaskSHA256']==rtl['darkMaskSHA256'],
                        'baselineAndCandidateFullRGBEqual':base['rgbSHA256']==rtl['rgbSHA256'],
                        'darkCounts':[base['darkPixelCount'],ltr['darkPixelCount'],rtl['darkPixelCount']]})
all_nonblank=all(v['hasMarkerInk'] and v['hasTextInk'] for r in records.values() for v in r['regions'])
receipt={'schema':'cherri-title-site-original-summary-pixels/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
         'scope':'Read-only decode of original PNG bytes and retained actual summary geometry; no new DOM or browser execution.',
         'decoderOriginal':digest(Path('/mnt/development/projects/cherri-continuous-preview-title-label-wrap-11243ca6/evidence/summary-visibility-diagnosis01/png-pixel-comparison.original.py')),
         'decoderFunctionByteExact':True,'analysisScript':digest(Path(__file__)),'records':records,'comparisons':comparisons,
         'allOriginalSummaryRegionsContainTextAndMarkerInk':all_nonblank,
         'allSevenCandidateLTRAndRTLFullRGBEqual':all(v['candidateLTRAndRTLFullRGBEqual'] for v in comparisons),
         'allSevenBaselineAndCandidateFullRGBEqual':all(v['baselineAndCandidateFullRGBEqual'] for v in comparisons),
         'observedMediaRendering':'Initial MCP rendering depicted blank candidate 320 RTL summaries; LTR and Voice summaries appeared visible. This interpretation is retained and checked against original pixels.',
         'browserInvocations':0,'packageBuilds':0,'imageEdits':0,'originalPNGsUnchanged':True}
for label,phase,filename,case_name,png_hash,result_hash in specs:
    assert digest(SITE/'evidence'/phase/filename)['sha256']==png_hash
    assert digest(SITE/'evidence'/phase/'result.original.json')['sha256']==result_hash
out=OUT/'pixels.original.json'
with out.open('x') as f: json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
assert json.loads(out.read_text())==json.loads(json.dumps(receipt))
print(json.dumps({'receipt':digest(out),'comparisons':comparisons,'allRegionsNonblank':all_nonblank,
                  'candidateLTRAndRTLFullRGBEqual':receipt['allSevenCandidateLTRAndRTLFullRGBEqual']}))
