"""Triage service requests by urgency, route to the right team and draft a response grounded in an approved article."""
from engine import iso, cents, missing


def run(x):
    articles=[r for r in x['articles'] if r['approved'] and r['topic']==x['topic'] and iso(r['expires'])>=iso(x['asof'])]
    remaining=x['sla_minutes']-x['age_minutes']
    issues=[]
    if x['account_specific'] and not x['verified']: issues.append('Identity check required')
    if x['severity']!='normal': issues.append('Priority escalation')
    if x['repeat_count']>=2: issues.append('Repeated contact')
    if remaining<=0: issues.append('Service deadline reached')
    if len(articles)!=1: issues.append('No unique approved current article')
    a=articles[0] if len(articles)==1 else None
    queue='identity support' if x['account_specific'] and not x['verified'] else a['team'] if a else 'specialist'
    return dict(ticket=x['ticket'],channel=x['channel'],queue=queue,minutes_left=remaining,
                article=a['id'] if a and not issues else None,draft=a['reply'] if a and not issues else None,
                priority='high' if issues else 'normal'),issues
