"""Fill in league games GameSheet doesn't list, from LIHockey.com box scores.

GameSheet sometimes drops a played league game from a team's schedule (it
stopped listing 14U's Sep 13 game vs Great Neck on 2026-10-15). pull_lihockey.py
keeps every game LI Hockey has a box score for in data/stats-lihockey-<team>.json;
this adds the ones GameSheet doesn't have to data/schedule-<team>.json, tagged
"source": "lihockey", so the site, the team calendars and the records all treat
them as league games. GameSheet wins whenever it lists the game itself.

It also drops the games listed in data/games-not-played.json (GameSheet game
ids the club says were never played, e.g. 14U's Oct 24 game at Great Neck),
which GameSheet keeps listing with no score.

And it fills in the score of a GameSheet game that has none yet from a box
score the team reported (data/boxscores-league-<team>.json), tagged
"scoreSource": "team", until GameSheet posts the score itself.

And it copies the goals and shots by period from GameSheet's scoresheet
(data/boxscores-gamesheet-<team>.json) into a team-reported box score that
has none, when the final scores agree.

Runs in pull-schedule.yml after both pulls. Safe to rerun: earlier fills are
dropped before matching again.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_calendars import DATA, MONTHS, same_game  # noqa: E402

TEAMS = ('10u', '14u')
SCORE = re.compile(r'^\d+-\d+$')
TIME = re.compile(r'\b\d{1,2}:\d{2}\s*[AP]M\b', re.I)


def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def to_game(g, division):
    """A stats-lihockey game in GameSheet's schedule shape, or None if it
    lacks a date or a final score."""
    d = g.get('detail') or {}
    when = datetime.strptime(d['isoDate'], '%Y-%m-%d')
    score = str(g.get('score') or '').replace(' ', '')
    if not SCORE.match(score) or g.get('result') not in ('W', 'L', 'T') or not g.get('opponent'):
        return None
    time = TIME.search(' '.join(str(x) for x in d.get('info') or []))
    return {
        'date': f'{MONTHS[when.month - 1]} {when.day}, {when.year}',
        'opponent': g['opponent'],
        'venue': 'Home' if g.get('home') else 'Away',
        'location': d.get('venue') or '',
        'time': time[0].upper() if time else '',
        'score': score,
        'result': g['result'],
        'gameId': f"lih-{g['id']}",
        'division': division,
        'source': 'lihockey',
        'url': g.get('url') or '',
    }


def covers(listed, game):
    """GameSheet's game is this one: same day, same opponent, and no
    conflicting score (two teams can share a name word on a doubleheader)."""
    if not same_game(listed, game):
        return False
    score = str(listed.get('score') or '').replace(' ', '')
    return not SCORE.match(score) or score == game['score']


def not_played(key):
    """Game ids data/games-not-played.json lists for a team."""
    return set((read(DATA / 'games-not-played.json') or {}).get(key) or {})


def team_scores(key):
    """Final scores from the league box scores the team reported, as
    {date, opponent, score, result} with the Rinx score first."""
    out = []
    for g in (read(DATA / f'boxscores-league-{key}.json') or {}).get('games') or []:
        d = g.get('detail') or {}
        teams = d.get('teams') or []
        us = next((t for t in teams if 'rinx' in (t.get('name') or '').lower()), None)
        them = next((t for t in teams if t is not us), None)
        try:
            when = datetime.strptime(d['isoDate'], '%Y-%m-%d')
            a, b = int(us['total']), int(them['total'])
        except (KeyError, TypeError, ValueError):
            continue
        if d.get('status') != 'Final' or not g.get('opponent'):
            continue
        out.append({'date': f'{MONTHS[when.month - 1]} {when.day}, {when.year}', 'opponent': g['opponent'],
                    'score': f'{a}-{b}', 'result': 'W' if a > b else 'L' if a < b else 'T'})
    return out


def fill_scores(key, games):
    """Give GameSheet games without a score the one the team reported."""
    reported = team_scores(key)
    for g in games:
        if g.get('source') == 'lihockey' or SCORE.match(str(g.get('score') or '').replace(' ', '')):
            continue
        hit = next((r for r in reported if same_game(g, r)), None)
        if hit:
            g.update(score=hit['score'], result=hit['result'], scoreSource='team')
            print(f"[{key}] score for {g.get('date')} vs {g.get('opponent')} from the team: {hit['score']} {hit['result']}")


def add_scoresheet_lines(key):
    """Periods and shots from GameSheet's scoresheet for team-reported box
    scores without them (same date, same final score)."""
    path = DATA / f'boxscores-league-{key}.json'
    kept = read(path)
    sheets = {(g.get('detail') or {}).get('isoDate'): g['detail']
              for g in (read(DATA / f'boxscores-gamesheet-{key}.json') or {}).get('games') or []
              if (g.get('detail') or {}).get('periodLabels')}
    if not isinstance(kept, dict) or not sheets:
        return

    def split(teams):
        us = next((t for t in teams if 'rinx' in (t.get('name') or '').lower()), None)
        return us, next((t for t in teams if t is not us), None)

    changed = False
    for g in kept.get('games') or []:
        d = g.get('detail') or {}
        sheet = sheets.get(d.get('isoDate'))
        if not sheet or d.get('periodLabels') or len(d.get('teams') or []) != 2 or len(sheet.get('teams') or []) != 2:
            continue
        ours, theirs = split(d['teams'])
        s_ours, s_theirs = split(sheet['teams'])
        if not (ours and theirs and s_ours and s_theirs):
            continue
        if (str(ours.get('total')), str(theirs.get('total'))) != (str(s_ours.get('total')), str(s_theirs.get('total'))):
            print(f"[{key}] {d['isoDate']}: GameSheet's score ({s_ours.get('total')}-{s_theirs.get('total')}) "
                  f"differs from the team's ({ours.get('total')}-{theirs.get('total')}), periods not copied")
            continue
        d['periodLabels'] = sheet['periodLabels']
        for t, st in ((ours, s_ours), (theirs, s_theirs)):
            t['periods'] = st.get('periods') or []
            if st.get('shots') and not t.get('shots'):
                t['shots'], t['shotsByPeriod'] = st['shots'], st.get('shotsByPeriod') or []
        if not d.get('time') and sheet.get('time'):
            d['time'] = sheet['time']
        changed = True
        print(f"[{key}] {d['isoDate']}: goals and shots by period from GameSheet")
    if changed:
        path.write_text(json.dumps(kept, indent=1, ensure_ascii=False) + '\n')


def fill(key):
    path = DATA / f'schedule-{key}.json'
    schedule = read(path)
    if not isinstance(schedule, dict):
        print(f'[{key}] skipped: schedule feed missing', file=sys.stderr)
        return
    drop = not_played(key)
    for g in schedule.get('games') or []:
        if str(g.get('gameId')) in drop:
            print(f"[{key}] dropped {g.get('date')} vs {g.get('opponent')} (not played)")
    schedule['games'] = [g for g in schedule.get('games') or [] if str(g.get('gameId')) not in drop]
    fill_scores(key, schedule['games'])
    add_scoresheet_lines(key)
    lihockey = read(DATA / f'stats-lihockey-{key}.json')
    if not isinstance(lihockey, dict):
        print(f'[{key}] LI Hockey feed missing, no fill', file=sys.stderr)
        path.write_text(json.dumps(schedule, indent=2))
        return
    listed = [g for g in schedule.get('games') or [] if g.get('source') != 'lihockey']
    division = (read(DATA / f'standings-{key}.json') or {}).get('division') or ''
    added = []
    for g in lihockey.get('games') or []:
        try:
            game = to_game(g, division)
        except (KeyError, TypeError, ValueError, AttributeError) as err:
            print(f"[{key}] skipped LI Hockey game {g.get('id')}: {err!r}", file=sys.stderr)
            continue
        if not game:
            continue
        match = next((s for s in listed if covers(s, game)), None)
        if match is None:
            added.append(game)
        elif not match.get('time') and game['time']:
            # GameSheet drops the start time once a game is final; LI Hockey keeps it.
            match['time'] = game['time']
    schedule['games'] = listed + added
    path.write_text(json.dumps(schedule, indent=2))
    for game in added:
        print(f"[{key}] added {game['date']} vs {game['opponent']} ({game['score']} {game['result']})")
    if not added:
        print(f'[{key}] GameSheet lists every LI Hockey game')


if __name__ == '__main__':
    for team in TEAMS:
        fill(team)
