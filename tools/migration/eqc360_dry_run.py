#!/usr/bin/env python3
"""Read-only ELECTRICAL QC 360 backup audit. No Firebase/Cloudflare access."""
import argparse, hashlib, json
from pathlib import Path
from typing import Any

RECORD_COLLECTIONS = {
    'areas','inspections','equipmentSurvey','reminders','projects',
    'customChecklists','dailyReports','measurements','weeklyActivities',
    'lightingForceRows','tests','ncs','materials','releases','assets'
}

def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), default=str).encode('utf-8')
def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()
def walk(value: Any):
    if isinstance(value, dict):
        for key, child in value.items():
            yield str(key), child
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield '', child
            yield from walk(child)
def photo_audit(store):
    embedded=[]; remote=[]; local=[]
    for path, value in walk(store):
        if not isinstance(value, str): continue
        low=value.lower()
        if low.startswith('data:image/') and ';base64,' in low:
            header, payload=value.split(',',1)
            embedded.append({'field_path_hint':path or '(array item)','mime_header':header.split(';')[0][5:],'encoded_characters':len(payload),'encoded_sha256':hashlib.sha256(payload.encode()).hexdigest()})
        elif low.startswith(('https://','http://')) and any(t in low for t in ('image','photo','upload','storage','.jpg','.jpeg','.png','.webp')):
            remote.append({'field_path_hint':path or '(array item)','url_host_hint':value.split('/')[2] if '://' in value else ''})
        elif low.startswith(('blob:','file:')): local.append({'field_path_hint':path or '(array item)','scheme':low.split(':',1)[0]})
    return {'embedded_image_data_uris':len(embedded),'embedded_image_data_uri_characters':sum(x['encoded_characters'] for x in embedded),'embedded_image_data_uri_details':embedded,'possible_remote_photo_urls':len(remote),'remote_photo_reference_hints':remote,'local_blob_or_file_references':len(local),'local_reference_hints':local}
def build_report(source: Path):
    raw=source.read_bytes(); doc=json.loads(raw)
    if not isinstance(doc,dict) or not isinstance(doc.get('store'),dict): raise ValueError('Expected export object containing store')
    store=doc['store']; collections={}; planned=synthetic=duplicates=0; unknown=[]
    for name,value in store.items():
        if name in RECORD_COLLECTIONS:
            if not isinstance(value,list): raise ValueError(f'{name} should be a list')
            seen=set(); missing=dups=0; hashes=[]
            for pos,item in enumerate(value):
                existing=item.get('id') if isinstance(item,dict) else None
                h=digest(item); rid=str(existing) if existing is not None and str(existing).strip() else f'dryrun:{name}:{pos:06d}:{h[:16]}'
                if not (existing is not None and str(existing).strip()): missing+=1; synthetic+=1
                if rid in seen: dups+=1
                seen.add(rid); hashes.append(h)
            planned+=len(value); duplicates+=dups
            collections[name]={'kind':'record_collection','source_count':len(value),'planned_rows':len(value),'missing_id_count':missing,'duplicate_id_count':dups,'content_hashes_sha256':hashes}
        else:
            if isinstance(value,dict): shape='object_map'
            elif isinstance(value,list): shape='state_array'
            else: shape=type(value).__name__
            collections[name]={'kind':'app_state','shape':shape,'entry_count':len(value) if isinstance(value,(dict,list,str)) else None,'payload_sha256':digest(value)}
            if name not in {'selectedChecklistBoard','checklistAreas','selectedChecklistEquipment','checkstate','selectedChecklist','boardChecklistSimplifiedV1','selectedChecklistArea','checklistSelected','checksubstate','checklistNotes','checklistCategory','technicalPreDeliveryChecklistV1','checklistSystem'}: unknown.append(name)
    return {'tool':'eqc360-read-only-dry-run-v2','source_file':source.name,'source_bytes':len(raw),'source_sha256':hashlib.sha256(raw).hexdigest(),'json_valid':True,'app':doc.get('app'),'exported_at':doc.get('exportedAt'),'collections':collections,'summary':{'store_keys':len(store),'record_collection_count':sum(x['kind']=='record_collection' for x in collections.values()),'app_state_key_count':sum(x['kind']=='app_state' for x in collections.values()),'planned_record_rows':planned,'synthetic_ids_required':synthetic,'duplicate_ids_detected':duplicates,'unclassified_keys':unknown,'photos':photo_audit(store)},'safety':{'source_modified':False,'firebase_contacted':False,'cloudflare_contacted':False,'data_imported':False,'payloads_or_photos_written_to_report':False},'next_gate':'Review photo paths and references, then run round-trip transformation tests before any staging import.'}
def main():
    p=argparse.ArgumentParser(); p.add_argument('backup',type=Path); p.add_argument('--report',type=Path); a=p.parse_args()
    rendered=json.dumps(build_report(a.backup),ensure_ascii=False,indent=2)+'\n'
    if a.report: a.report.write_text(rendered,encoding='utf-8')
    else: print(rendered,end='')
if __name__=='__main__': main()
