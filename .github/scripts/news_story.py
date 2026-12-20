"""Game Update copy with some life in it, for build_news.py.

story() writes a card's headline and body from whatever the site knows about a
game. That is always the score, plus the box score when there is one: who
scored and how often, the game-winner, playmakers, a big period, shots, the
goalie's line, and for league games the record and winning streak. Opening
lines play on the opponent's name (the Bruins go into hibernation, the Kings
lose their crown, North Park becomes a walk in the park), with plain lines for
teams without a theme.

Wording is fixed per game, so a card keeps its copy from one run to the next:
small choices come from a hash of the game, and the themed lines rotate through
a team's games against the same opponent in date order (register() them all
first), so two games against the Islanders don't share a headline.
"""

import hashlib
import re

NUMBER = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight',
          9: 'nine', 10: 'ten', 11: 'eleven', 12: 'twelve'}
ORDINAL = {2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth', 6: 'sixth', 7: 'seventh', 8: 'eighth',
           9: 'ninth', 10: 'tenth', 11: 'eleventh', 12: 'twelfth'}
TURNS = {}  # (age, theme word) -> sorted dates of that team's games vs that theme

# Opponent themes, matched on a word in the opponent's name (first match wins).
# "beat": headline verb phrases, third person singular ("10U Sends the Bruins
# Into Hibernation"). "lead": the body's opening sentence. Placeholders:
# {label} 10U Squirts, {score} 8-0, {where} at Parkwood Ice Rink, {win} a
# shutout / a rout / a win.
THEMES = [
    ('bruins', {
        'nick': 'the Bruins',
        'beat': ['Sends the Bruins Into Hibernation', "Raids the Bruins' Den", 'Bears Down on the Bruins'],
        'lead': ["The {label} walked into the Bruins' den and came out with {win}, {score} {where}.",
                 'The {label} sent the Bruins into early hibernation with {win}, {score} {where}.',
                 'The {label} bore down on the Bruins from the opening faceoff for {win}, {score} {where}.'],
    }),
    ('kings', {
        'nick': 'the Kings',
        'beat': ['Dethrones the Kings', "Knocks the Crown Off the Kings", 'Gives the Kings the Royal Treatment'],
        'lead': ['The {label} knocked the crown right off the Kings with {win}, {score} {where}.',
                 'Long live the {label}: they dethroned the Kings with {win}, {score} {where}.',
                 'The {label} gave the Kings the royal treatment with {win}, {score} {where}.'],
    }),
    ('islanders', {
        'nick': 'the Islanders',
        'beat': ['Leaves the Islanders Stranded', 'Sinks the Islanders', 'Leaves the Islanders Lost at Sea'],
        'lead': ['The {label} left the Islanders stranded with {win}, {score} {where}.',
                 'No lifeline for the Islanders: the {label} rolled to {win}, {score} {where}.',
                 'The {label} left the Islanders lost at sea with {win}, {score} {where}.'],
    }),
    ('sharks', {
        'nick': 'the Sharks',
        'beat': ['Turns the Tide on the Sharks', 'Takes the Bite Out of the Sharks', 'Leaves the Sharks Toothless'],
        'lead': ['The {label} turned the tide on the Sharks with {win}, {score} {where}.',
                 'The {label} took the bite out of the Sharks with {win}, {score} {where}.',
                 'The Sharks were left toothless as the {label} rolled to {win}, {score} {where}.'],
    }),
    ('lightning', {
        'nick': 'the Lightning',
        'beat': ['Strikes First and Often vs. the Lightning', 'Steals the Thunder From the Lightning', 'Grounds the Lightning'],
        'lead': ['Lightning struck again and again, just not for the other team, as the {label} won {score} {where}.',
                 'The {label} stole the thunder from the Lightning with {win}, {score} {where}.',
                 'The {label} grounded the Lightning with {win}, {score} {where}.'],
    }),
    ('wildcats', {
        'nick': 'the Wildcats',
        'beat': ['Tames the Wildcats', 'Declaws the Wildcats', 'Puts the Wildcats in Their Cage'],
        'lead': ['The {label} tamed the Wildcats with {win}, {score} {where}.',
                 'The {label} declawed the Wildcats with {win}, {score} {where}.',
                 'The {label} put the Wildcats back in their cage with {win}, {score} {where}.'],
    }),
    ('tigers', {
        'nick': 'the Tigers',
        'beat': ['Tames the Tigers', 'Earns Its Stripes vs. the Tigers'],
        'lead': ['The {label} tamed the Tigers with {win}, {score} {where}.',
                 'The {label} earned their stripes against the Tigers with {win}, {score} {where}.'],
    }),
    ('lions', {
        'nick': 'the Lions',
        'beat': ["Takes the Lion's Share", 'Silences the Lions'],
        'lead': ["The {label} took the lion's share with {win}, {score} {where}.",
                 'The {label} silenced the Lions with {win}, {score} {where}.'],
    }),
    ('aviator', {
        'nick': 'the Aviators',
        'beat': ['Grounds the Aviators', 'Clips the Aviators’ Wings'],
        'lead': ['The {label} grounded the Aviators with {win}, {score} {where}.',
                 'The Aviators never got off the ground as the {label} rolled to {win}, {score} {where}.'],
    }),
    ('hawks', {
        'nick': 'the Hawks',
        'beat': ["Clips the Hawks' Wings", 'Soars Past the Hawks'],
        'lead': ["The {label} clipped the Hawks' wings with {win}, {score} {where}.",
                 'The {label} soared past the Hawks with {win}, {score} {where}.'],
    }),
    ('selects', {
        'nick': 'the Selects',
        'beat': ['Hand-Picks a Win Over the Selects', 'Outclasses the Selects'],
        'lead': ['The {label} proved the more select side with {win}, {score} {where}.',
                 'The {label} outclassed the Selects with {win}, {score} {where}.'],
    }),
    ('cyclones', {
        'nick': 'the Cyclones',
        'beat': ['Storms Past the Cyclones', 'Whips Up a Storm vs. the Cyclones'],
        'lead': ['The {label} whipped up a storm of their own to blow past the Cyclones, {score} {where}.',
                 'The {label} weathered the Cyclones and stormed to {win}, {score} {where}.'],
    }),
    ('stars', {
        'nick': 'the Stars',
        'beat': ['Outshines the Stars', 'Leaves the Stars Seeing Stars'],
        'lead': ['The {label} outshone the Stars with {win}, {score} {where}.',
                 'The {label} left the Stars seeing stars with {win}, {score} {where}.'],
    }),
    ('beaver', {
        'nick': 'Beaver Dam',
        'beat': ['Breaks the Dam', 'Opens the Floodgates at Beaver Dam'],
        'lead': ['The floodgates opened as the {label} broke the dam with {win}, {score} {where}.',
                 'The {label} opened the floodgates for {win}, {score} {where}.'],
    }),
    ('gulls', {
        'nick': 'the Gulls',
        'beat': ["Clips the Gulls' Wings", 'Leaves the Gulls Grounded'],
        'lead': ["The {label} clipped the Gulls' wings with {win}, {score} {where}.",
                 'The Gulls never took flight as the {label} rolled to {win}, {score} {where}.'],
    }),
    ('panthers', {
        'nick': 'the Panthers',
        'beat': ['Pounces on the Panthers', 'Tames the Panthers'],
        'lead': ['The {label} pounced on the Panthers for {win}, {score} {where}.',
                 'The {label} tamed the Panthers with {win}, {score} {where}.'],
    }),
    ('phantoms', {
        'nick': 'the Phantoms',
        'beat': ['Makes the Phantoms Disappear', 'Leaves the Phantoms Seeing Ghosts'],
        'lead': ['The {label} made the Phantoms disappear with {win}, {score} {where}.',
                 'The {label} left the Phantoms seeing ghosts with {win}, {score} {where}.'],
    }),
    ('genesis', {
        'nick': 'Genesis',
        'beat': ['Has the Final Word vs. Genesis', 'Rewrites the Story vs. Genesis'],
        'lead': ['In the beginning there was Genesis; in the end, the {label} won {score} {where}.',
                 'The {label} had the final word against Genesis with {win}, {score} {where}.'],
    }),
    ('north park', {
        'nick': 'North Park',
        'beat': ['Makes It a Walk in the Park', 'Takes a Stroll Through North Park', 'Runs the Park'],
        'lead': ['It was a walk in the park for the {label}, who beat North Park {score} {where}.',
                 'The {label} took a brisk stroll through North Park, winning {score} {where}.',
                 'The {label} ran the park with {win}, {score} {where}.'],
    }),
    ('rangers', {
        'nick': 'the Rangers',
        'beat': ['Rounds Up the Rangers', 'Ropes In the Rangers'],
        'lead': ['The {label} rounded up the Rangers with {win}, {score} {where}.'],
    }),
    ('express', {
        'nick': 'the Express',
        'beat': ['Derails the Express', 'Stops the Express in Its Tracks'],
        'lead': ['The {label} derailed the Express with {win}, {score} {where}.'],
    }),
]
PLAIN = {
    'nick': None,
    'beat': ['Rolls Past {opp}', 'Cruises Past {opp}', 'Powers Past {opp}', 'Skates Past {opp}'],
    'lead': ['The {label} rolled past {opp} with {win}, {score} {where}.',
             'The {label} took care of business against {opp}, winning {score} {where}.',
             'The {label} powered past {opp} with {win}, {score} {where}.'],
}


def digest(text):
    return int(hashlib.sha1(text.encode()).hexdigest(), 16)


def pick(options, seed, salt=''):
    """One option for this game, the same on every run."""
    return options[digest(f'{seed}|{salt}') % len(options)]


def theme_key(opp):
    low = (opp or '').lower()
    return next((word for word, _ in THEMES if word in low), '')


def theme_for(opp):
    return dict(THEMES).get(theme_key(opp), PLAIN)


def register(age, opp, iso):
    """Note a game so themed lines rotate through games vs the same opponent."""
    dates = TURNS.setdefault((age, theme_key(opp)), [])
    if iso and iso not in dates:
        dates.append(iso)
        dates.sort()


def rotate(options, age, opp, iso, salt):
    """The next themed line for this team's nth game vs this opponent."""
    dates = TURNS.get((age, theme_key(opp))) or []
    turn = dates.index(iso) if iso in dates else digest(iso or '')
    return options[(digest(f'{age}|{theme_key(opp)}|{salt}') + turn) % len(options)]


def n(x):
    try:
        return int(float(str(x)))
    except (TypeError, ValueError):
        return 0


def last(name):
    return name.split()[-1]


def join(items):
    items = list(items)
    if len(items) <= 2:
        return ' and '.join(items)
    return ', '.join(items[:-1]) + f' and {items[-1]}'


def cap(s):
    return s[0].upper() + s[1:] if s else s


def a_n(word):
    return f"{'an' if word[:1] in 'aeiou' else 'a'} {word}"


def win_word(us, them, seed):
    margin = us - them
    if them == 0 and margin >= 7:
        return pick(['a shutout rout', 'a lopsided shutout', 'a dominant shutout'], seed, 'win')
    if them == 0:
        return 'a shutout'
    if margin >= 7:
        return pick(['a rout', 'a runaway win', 'a lopsided win'], seed, 'win')
    if margin >= 4:
        return pick(['a convincing win', 'a commanding win'], seed, 'win')
    if margin == 1:
        return 'a nail-biter'
    return 'a solid win'


def scorer_lines(skaters, seed):
    """Who scored, in words, biggest nights first: ("Matthew Grosskurth and
    Sean Fox each bagged a hat trick, and three others scored", multi-goal skaters)."""
    scorers = sorted((p for p in skaters if n(p.get('g')) > 0), key=lambda p: (-n(p.get('g')), -n(p.get('a'))))
    if not scorers:
        return '', []
    big = [p for p in scorers if n(p['g']) >= 2]
    rest = [p for p in scorers if n(p['g']) == 1]
    groups = {}
    for p in big:
        groups.setdefault(n(p['g']), []).append(p['name'])
    parts = []
    for g, names in sorted(groups.items(), reverse=True):
        if g >= 4:
            what = f'erupted for {NUMBER.get(g, g)} goals'
        elif g == 3:
            what = pick(['bagged a hat trick', 'recorded a hat trick', 'notched a hat trick'], seed, f'hat{len(parts)}')
        else:
            what = pick(['struck twice', 'scored twice', 'found the net twice'], seed, f'two{len(parts)}')
        if len(names) > 1:
            what = 'each ' + what
        parts.append(f'{join(names)} {what}')
    sentence = join(parts)
    if rest and big:
        if len(rest) <= 3 and len(sentence) < 90:
            tail = pick(['rounded out the scoring', 'also lit the lamp', 'chipped in with goals'], seed, 'rest')
            sentence += f", and {join(p['name'] for p in rest)} {tail if len(rest) > 1 else tail.replace('chipped in with goals', 'chipped in a goal')}"
        else:
            sentence += f", and {NUMBER.get(len(rest), len(rest))} {'others' if len(rest) > 1 else 'other'} added {'a goal apiece' if len(rest) > 1 else 'a goal'}"
    elif rest:
        if len(rest) >= 4:
            sentence = f"{cap(NUMBER.get(len(rest), str(len(rest))))} different skaters scored: {join(p['name'] for p in rest)}"
        else:
            sentence = f"{join(p['name'] for p in rest)} {'scored' if len(rest) > 1 else 'scored the goal'}"
    return sentence, big


def playmaker(skaters):
    p = max(skaters, key=lambda r: n(r.get('a')), default=None)
    if p and n(p.get('a')) >= 2:
        return f"{p['name']} set up {NUMBER.get(n(p['a']), p['a'])} goals"
    return ''


def goalie_line(goalies, them, seed):
    """The Rinx goalie(s), when the box score has saves."""
    gs = [g for g in goalies if n(g.get('sv')) or n(g.get('sa'))]
    if not gs:
        return ''
    if them == 0:
        if len(gs) > 1:
            return f"{join(g['name'] for g in gs)} combined on the shutout"
        g = gs[0]
        sv = n(g['sv'])
        if sv <= 5:
            shots = 'the only shot' if sv == 1 else 'both shots' if sv == 2 else f'all {NUMBER.get(sv, sv)} shots'
            return f"{g['name']} was perfect in net, stopping {shots}"
        return f"{g['name']} turned away all {sv} shots for the shutout"
    if len(gs) == 1:
        g = gs[0]
        return pick([f"{g['name']} stopped {g['sv']} of {g['sa']} shots",
                     f"{g['name']} made {g['sv']} saves in net"], seed, 'goalie')
    return f"{join(g['name'] for g in gs)} shared the net"


def periods_line(rinx, opp, seed):
    """A big period or scoring in every one (LI Hockey and GameSheet box scores)."""
    ps = [n(x) for x in rinx.get('periods') or []]
    labels = ['first', 'second', 'third']
    if len(ps) < 3:
        return ''
    best = max(range(3), key=lambda i: ps[i])
    if ps[best] >= 4:
        word = NUMBER.get(ps[best], str(ps[best]))
        return pick([f"{cap(a_n(word))}-goal {labels[best]} period broke it open",
                     f"The {labels[best]} period did the damage, with {word} goals"], seed, 'period')
    if all(ps[:3]):
        return 'Rinx scored in every period'
    return ''


def shots_line(rinx, opp, opp_name):
    """Shots, from the scoresheet's team shots or both teams' goalies."""
    if str(rinx.get('shots') or '').isdigit() and str(opp.get('shots') or '').isdigit():
        ours, theirs = n(rinx['shots']), n(opp['shots'])
    else:
        ours = sum(n(g.get('sa')) for g in opp.get('goalies') or [])
        theirs = sum(n(g.get('sa')) for g in rinx.get('goalies') or [])
    if ours >= 25 and ours >= 3 * max(theirs, 1):
        return f"Rinx outshot {opp_name} {ours}-{theirs}"
    return ''


def first_goal_line(goals, them, seed):
    """The game-winner, when the box score has the order of the goals."""
    rinx_goals = [g for g in goals or [] if 'rinx' in (g.get('team') or '').lower()]
    if not rinx_goals or not goals:
        return ''
    if them == 0 and 'rinx' in (goals[0].get('team') or '').lower():
        who = goals[0]['scorer']['name']
        return pick([f"{who} opened the scoring, and that was all Rinx needed",
                     f"{who}'s opener held up as the game-winner"], seed, 'gwg')
    return ''


def a_or_an(score):
    """'an 8-0 record', 'an 11-1 record', 'a 9-0 record'."""
    return 'an' if re.match(r'(?:8|11|18)\b', score) else 'a'


def story(detail, team, opp_raw, opp_name, seed, where, names=None, context='', record=''):
    """(title, body) from a box score detail: teams with skaters, goalies and
    periods, and the goals in order when the box score has them. `names` maps
    roster names to the ones families use ("Stephen Kull" -> "Stevie Kull")."""
    names = names or {}
    rename = lambda people: [{**p, 'name': names.get(p['name'], p['name'])} for p in people or []]  # noqa: E731
    rinx = next(t for t in detail['teams'] if 'rinx' in t['name'].lower())
    opp = next(t for t in detail['teams'] if t is not rinx)
    rinx = {**rinx, 'skaters': rename(rinx.get('skaters')), 'goalies': rename(rinx.get('goalies'))}
    goals = [{**g, 'scorer': {**g['scorer'], 'name': names.get(g['scorer']['name'], g['scorer']['name'])}}
             for g in detail.get('goals') or [] if g.get('scorer')]
    us, them = n(rinx['total']), n(opp['total'])
    return write(team, us, them, opp_raw, opp_name, seed, where, rinx, opp, goals, context, record,
                 detail.get('isoDate') or '')


def headline(team, us, them, opp_raw, opp_name, iso=''):
    """The card's headline: always about the team and the opponent. Players
    get their due in the body."""
    age = team['age']
    score = f'{max(us, them)}-{min(us, them)}'
    if us == them:
        return f'{age} Battles {opp_name} to {a_or_an(score)} {score} Tie'
    if us < them:
        return f'{age} Edged by {opp_name}, {score}' if them - us == 1 else f'{age} Falls to {opp_name}'
    beat = rotate(theme_for(opp_raw)['beat'], age, opp_raw, iso, 'beat').format(opp=opp_name)
    kind = 'Shutout' if them == 0 else 'Win'
    return rotate([f'{age} {beat}, {score}', f'{age} {beat} in {score} {kind}'], age, opp_raw, iso, 'form')


BUDGET = 350  # characters of body copy, so a card stays a quick read


def write(team, us, them, opp_raw, opp_name, seed, where, rinx=None, opp=None, goals=(), context='', record='',
          iso=''):
    """The copy itself; rinx/opp are box score sides, or None for score only."""
    age, label = team['age'], team['label']
    score = f'{max(us, them)}-{min(us, them)}'
    theme = theme_for(opp_raw)
    nick = theme['nick'] or opp_name
    skaters = (rinx or {}).get('skaters') or []
    goalies = (rinx or {}).get('goalies') or []
    scorers, big = scorer_lines(skaters, seed)
    tail = f' {context}' if context else ''
    if us > them:
        win = win_word(us, them, seed)
        lead = rotate(theme['lead'], age, opp_raw, iso, 'lead').format(
            label=label, score=score, where=where, win=win, opp=opp_name)
        lead = lead[:-1] + f'{tail}.'
        goalie = goalie_line(goalies, them, seed)
        extras = [x for x in (
            goalie if them == 0 else '',
            first_goal_line(goals, them, seed),
            periods_line(rinx or {}, opp or {}, seed),
            playmaker(skaters),
            shots_line(rinx or {}, opp or {}, nick),
            goalie if them else '',
        ) if x]
        body = lead
        # what matters most first: who scored, the best detail, the record
        more = [cap(x) + '.' for x in extras[:2]]
        for sentence in ([cap(scorers) + '.'] if scorers else []) + more[:1] + ([record] if record else []) + more[1:]:
            if len(body) + 1 + len(sentence) <= BUDGET:
                body += ' ' + sentence
        return headline(team, us, them, opp_raw, opp_name, iso), body
    # Losses and ties: honest and upbeat, no theme.
    if us == them:
        lead = f'The {label} and {opp_name} skated to {a_or_an(score)} {score} tie {where}{tail}.'
    elif them - us == 1:
        lead = f'The {label} came up a goal short against {opp_name}, {score}, {where}{tail}.'
    else:
        lead = f'{opp_name} beat the {label} {score} {where}{tail}.'
    title = headline(team, us, them, opp_raw, opp_name, iso)
    body = [lead]
    if scorers:
        body.append(cap(scorers) + ' for Rinx.')
    g = goalie_line(goalies, them, seed)
    if g:
        body.append(cap(g) + '.')
    return title, ' '.join(body)
