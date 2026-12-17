"""Prepare hand-authored proposals for a fictional KB. Never approve or publish."""
import argparse
import json
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gkif.governance import Governance
from gkif.index import build


SCHEMA={
    'name':'Fictional support vocabulary',
    'kinds':[
        {'id':'incident','definition':'A named report of observed service disruption. It does not establish a cause.'},
        {'id':'application','definition':'A named software application. Equal names need explicit review before cross-document identity linking.'},
        {'id':'release','definition':'A named software release. A release entry alone does not establish deployment.'},
        {'id':'ticket','definition':'A tracked change item named in a release record.'},
        {'id':'config_key','definition':'A configuration key name, distinct from its value or permission to act.'}],
    'predicates':[
        {'id':'INCIDENT_AFFECTS','domain':'incident','range':'application','definition':'The source reports observed disruption for this application. This is not a cause statement.','required_qualifiers':['environment']},
        {'id':'RUNS_RELEASE','domain':'application','range':'release','definition':'The source states that the application ran this release in the quoted scope.','required_qualifiers':['environment']},
        {'id':'RELEASE_CONTAINS_TICKET','domain':'release','range':'ticket','definition':'The release register includes the ticket. Inclusion does not establish fault.','required_qualifiers':[]},
        {'id':'CONFIGURED_BY','domain':'application','range':'config_key','definition':'The source names a configuration key for this application in the quoted scope.','required_qualifiers':['environment']},
        {'id':'PLANNED_RELEASE','domain':'application','range':'release','definition':'The source describes a planned release, with planned modality required during review. It does not establish deployment.','required_qualifiers':['environment']}],
    'contracts':[{'id':'incident_context','description':'Find observed release and configuration context for the incident. This contract does not determine root cause.','seed_kind':'incident','routes':[
        {'id':'release_tickets','predicates':['INCIDENT_AFFECTS','RUNS_RELEASE','RELEASE_CONTAINS_TICKET'],'cardinality':'all_observed'},
        {'id':'configuration','predicates':['INCIDENT_AFFECTS','CONFIGURED_BY'],'cardinality':'exactly_one'}]}]}


def prepare(state):
    kb=Path(__file__).with_name('adaptive_kb')
    build(kb,state)
    with closing(Governance(state)) as g:
        profile=g.profile()
        provenance={'producer':'hand-authored fictional example','model_inference':False,
                    'notice':'This demo stages a queue only. A person must review it in Studio.'}
        schema=g.stage_schema(SCHEMA,profile['snapshot'],provenance)
        cases=[
            ('support.md','I-42','incident','INCIDENT_AFFECTS','Ledgerdesk','application','production','asserted',
             'During the production window, incident I-42 recorded delayed requests in Ledgerdesk.'),
            ('releases.md','Ledgerdesk','application','RUNS_RELEASE','R-24','release','production','asserted',
             'Ledgerdesk was running release R-24 in production on 2026-12-01.'),
            ('releases.md','R-24','release','RELEASE_CONTAINS_TICKET','T-19','ticket',None,'asserted',
             'The register for R-24 lists ticket T-19.'),
            ('settings.md','Ledgerdesk','application','CONFIGURED_BY','RETRY_CAP','config_key','production','asserted',
             'The configuration for Ledgerdesk uses key RETRY_CAP in production.'),
            ('releases.md','Ledgerdesk','application','PLANNED_RELEASE','R-25','release','staging','planned',
             'Release R-25 is planned for Ledgerdesk in staging.')]
        created=[]
        for path,subject,sk,predicate,object,ok,environment,modality,quote in cases:
            passage=next(p for p in profile['passages'] if p['path']==path and quote in p['body'])
            pid=passage['id']
            # The hand-authored fixture identifies each mention in its exact sentence.
            # The runtime itself never guesses which repeated occurrence a model meant.
            def occurrence(label):
                start=passage['body'].index(quote)+quote.index(label)
                return sum(1 for i in range(start+1) if passage['body'].startswith(label,i))
            payload={'mentions':[{'id':'s','kind':sk,'passage_id':pid,'quote':subject,'occurrence':occurrence(subject)},
                                 {'id':'o','kind':ok,'passage_id':pid,'quote':object,'occurrence':occurrence(object)}],
                'claims':[{'subject':'s','predicate':predicate,'object':'o','evidence':[{'passage_id':pid,'quote':quote}],
                    'polarity':'positive','modality':modality,
                    'qualifiers':[{'name':'environment','value':environment,'passage_id':pid,'quote':quote}] if environment else []}],
                'abstentions':[],'schema_gaps':[]}
            result=g.stage_extraction(schema['id'],profile['snapshot'],payload,provenance,[pid])
            if result['errors']:raise RuntimeError(result['errors'])
            created.extend(result['candidate_ids'])
        return {'state':str(Path(state).resolve()),'kb':str(kb.resolve()),'schema_id':schema['id'],
                'pending_candidate_ids':created,'notice':'No model ran. No schema or claim was approved. Open Studio to review this fictional queue.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--state',default='.gkif-adaptive-demo')
    args=p.parse_args();print(json.dumps(prepare(args.state),indent=2))
