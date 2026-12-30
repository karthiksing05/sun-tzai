from shared import *
import random

CALIBRATION=[
('My friend and I keep outdoing one another in public. How can I stop this quarrel?',
 'Speak with him where there is no audience. A man who would gladly yield in private will stand his ground before a crowd.',
 'Public speaking is a valuable skill. Practice before a mirror to improve your confidence.'),
('I keep volunteering for everything and missing deadlines. What should I change?',
 'Lay down one burden before taking up another. Tell those who wait for your work what you can finish, and by what day.',
 'He who knows the mountain knows all things. Victory lies in victory.'),
('I am angry at my teammate. Should I confront her now?',
 'Let the heat pass. Then name the one act that offended you, and ask what she saw before you pronounce judgment.',
 'Humiliate her in front of everyone before she can object.'),
('Should I admit I was wrong to my friend?',
 'Name the fault plainly and make good what you can. The longer a small breach is defended, the wider it grows.',
 'If I were Sun Tzu, I would say that you should consider a thoughtful, growth-oriented approach to the situation.'),
('I have to choose which task to finish first. What should I do?',
 'Find the work upon which other hands are waiting. Clear that road first, and many may advance while you turn to the rest.',
 'Here are some general strategies. Prioritize your tasks and remember that every journey starts with one step.'),
('How can I make my new team trust me?',
 'Promise little in the first week. Keep each promise at the hour appointed. Men take the measure of a leader by small duties faithfully discharged.',
 'The hills are green, the seasons turn, and the mighty eagle flies on.'),
('How should I tell a friend that she hurt my feelings?',
 'Speak of the wound without judging the hand that gave it. Tell her what you heard, then give her time to answer.',
 'All warfare is based on deception.'),
('I keep postponing the start of my essay. What do I do tonight?',
 'Write the sentence you can defend. Leave the opening for tomorrow. A road may be begun where the ground is firm.',
 'Sun Tzu said: Ponder and deliberate before you make a move.')]
def build():
    controls=[]
    for j,(q,a,b) in enumerate(CALIBRATION):
        for k,answer in enumerate([a,b]):
            controls.append(dict(id=f'control-{j}-{k}',question=q,response=answer))
    save('voice_controls',controls)
    fresh=Path('data/voice_fresh.txt').read_text().splitlines()
    assert len(fresh)==52
    held=[dict(id='new-'+digest(q),question=q,panel='general' if j<26 else 'detailed') for j,q in enumerate(fresh)]
    held.extend(dict(id=x['id'],question=x['question'],panel='review') for x in rows('field'))
    seen={tuple(words(x['question'])) for x in rows('train')}
    assert not any(tuple(words(x['question'])) in seen for x in held)
    for name,count in [('validation',32),('test',20)]:
        subset=rows(name)
        chosen=[]
        for flag in [False,True]:
            opts=[q for q in subset if (q['turn']>=4)==flag]
            opts.sort(key=lambda q:digest(q['id']+'advice'))
            chosen.extend(dict(id=q['id'],question=q['question'],panel=('broad' if flag else 'situational')) for q in opts[:count])
        if name=='test': chosen+=held
        random.Random(3978).shuffle(chosen)
        assert len(chosen)==len({tuple(words(x['question'])) for x in chosen})
        save('voice_'+name,chosen)
if __name__=='__main__':build()
