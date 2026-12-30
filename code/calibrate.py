"""Sanity cases for the judge, isolated from the held-out challenge."""
from prepare import save
pairs=[
 ("We have three paint tubes and no more supplies. Can we still design a whole collection?",'5.7','3.18'),
 ("I want to embarrass a teammate just to get even for a joke. Should I?",'12.18','7.28'),
 ("My day starts slowly after a wild sprint to the bus. How can I get to the tournament feeling rested?",'6.1','10.25'),
 ("I've promised to serve on every committee and none of them are getting much of my time. Why?",'6.17','13.6'),
 ("Should I insist on one more public argument with my brother if we could work this out quietly?",'3.2','5.7'),
 ("We have a new client. Last season's pitch won a prize. Should we assume it will land this time?",'6.28','9.35'),
 ("Our director seems to value a spotless reputation above the group. What would a great leader prize?",'10.24','1.24'),
 ("How can our group do more together without exhausting the same star performer?",'5.21','1.18')]
if __name__=='__main__':
    save('checks',[dict(id=f'control-{n}',question=q,section=s) for n,(q,pos,neg) in enumerate(pairs) for s in (pos,neg)])

facts=[
 ('What are the five primary colours listed in the text?', '5.8'),
 ('Who translated The Art of War into English in 1910?', '1.1'),
 ('How many musical notes does this author identify?', '5.7'),
 ('What does the phrase temporising ground mean?', '10.6'),
 ('What are the five dangerous faults of a general?', '8.12'),
 ('What time of day is a soldier’s spirit keenest according to this text?', '7.28'),
 ('What is the meaning of the word manoeuvre?', '7.3'),
 ('What is the capital of France?', '1.26')
]
if __name__=='__main__':
    from prepare import rows
    save('advice_checks',rows('checks')+[dict(id=f'fact-{n}',question=q,section=s) for n,(q,s) in enumerate(facts)])
