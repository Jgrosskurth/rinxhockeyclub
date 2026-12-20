"""Homepage "Game Update" cards, one per completed game: data/game-news.json.

Each card says something specific about its game:
- League games: LI Hockey's recap headline and the recap's opening lines,
  shortened, with LI Hockey's long team names cut down ("Rinx Hockey 10U
  Silver – O'Donoghue" -> "Rinx 10U", "LI Sharks 10U Silver – Davis" -> "LI Sharks").
- Every other game is written by news_story.py: an opening line themed on
  the opponent, then the box score's standout performances (hat tricks, the
  game-winner, playmakers, a big period, shots, the goalie), plus the league
  record and winning streak for league games. That covers LI Hockey games
  without a recap, the team's own league and exhibition box scores
  (data/boxscores-league-<team>.json, data/boxscores-exhibition-<team>.json),
  tournament games from GameSheet, and score-only games from the schedules.

Every game appears once, even when GameSheet and LI Hockey both list it, and
cards carry the game's date and start time so the homepage can order them by
when they were played. Runs in pull-schedule.yml after the pulls.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_calendars import DATA, same_game, tidy_team  # noqa: E402
from news_story import a_or_an, headline, register, story, write  # noqa: E402

TEAMS = {
    '10u': {'age': '10U', 'label': '10U Squirts', 'coach': "O['’]Donoghue",
            'events': [('mid-atlantic', 'the Mid-Atlantic Fall Classic', 'Mid-Atlantic')]},
    '14u': {'age': '14U', 'label': '14U Bantams', 'coach': 'Skillman', 'events': []},
}
# LI Hockey's names for players who go by another name on the roster.
NAMES = {'Donald Pierre Canel': 'DJ Pierre Canel', 'Stephen Kull': 'Stevie Kull',
         'Konstantinos Krokidis': 'Kosta Krokidis', 'Joseph Azar': 'Joe Azar'}
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
          'September', 'October', 'November', 'December']
SCORE = re.compile(r'^(\d+)-(\d+)$')
NUMBER_WORDS = {3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten',
                11: 'eleven', 12: 'twelve'}
TIME = re.compile(r'(\d{1,2}):(\d{2})\s*([AP])M', re.I)


def read(name):
    try:
        return json.loads((DATA / name).read_text())
    except (OSError, ValueError):
        return {}


def clock(text):
    """'8:15 AM' -> '08:15' (24h), or '' when there's no time."""
    m = TIME.search(text or '')
    if not m:
        return ''
    h = int(m[1]) % 12 + (12 if m[3].upper() == 'P' else 0)
    return f'{h:02d}:{m[2]}'


def sheet_iso(date):
    """'Oct 18, 2026' -> '2026-10-18'."""
    try:
        return datetime.strptime(date.strip(), '%b %d, %Y').strftime('%Y-%m-%d')
    except ValueError:
        return ''


def long_date(iso):
    d = datetime.strptime(iso, '%Y-%m-%d')
    return f'{MONTHS[d.month - 1]} {d.day}, {d.year}'


def tidy_text(s, team):
    """LI Hockey copy -> homepage copy: short team names, roster first names."""
    age, coach = team['age'], team['coach']
    s = s.replace('–', '-').replace('—', '-')
    s = re.sub(rf"Rinx Hockey(?:'s)?\s+{age}\s+Silver\s*-\s*{coach}", f'Rinx {age}', s, flags=re.I)
    s = re.sub(rf"Rinx Hockey\s+{coach}\b", f'Rinx {age}', s)
    s = re.sub(rf"Rinx\s+{coach}\b", f'Rinx {age}', s)
    s = re.sub(r'\bRinx Hockey\b', 'Rinx', s)
    s = re.sub(rf"(?<![A-Z][a-z]{{2}} )(?<!Bradley )\b{coach}\b(?= (?:improved|stayed|moved|remained|kept|fell|is|was))", 'Rinx', s)
    # opponents: "LI Sharks 10U Silver - Davis" -> "LI Sharks"
    s = re.sub(r"\s+\d{1,2}U\s+Silver\s*-\s*[A-Z][\w'’.-]+(?:\s+(?:Jr|Sr)\.?)?", '', s)
    for wrong, right in NAMES.items():
        s = s.replace(wrong, right)
    return re.sub(r'\s+', ' ', s).strip()


def shorten(lead, team, avoid=()):
    """First sentence of the recap's opening paragraph, plus the second when
    both are short. Sentences naming a player in `avoid` (a corrected stat
    line) are dropped."""
    sentences = [x for x in re.split(r'(?<=[.!?])\s+(?=[A-Z“"])', tidy_text(lead, team)) if x]
    sentences = [x for x in sentences if not any(a.split()[-1] in x for a in avoid)]
    if not sentences:
        return ''
    out = sentences[0]
    if len(sentences) > 1 and len(out) < 150 and len(out) + len(sentences[1]) < 270:
        out = f'{out} {sentences[1]}'
    return out


def title_with_age(title, team):
    """Make sure the headline says which team: 'as Rinx Blanks' -> 'as Rinx 10U Blanks'."""
    if team['age'] in title:
        return title
    return re.sub(r'\bRinx\b', f"Rinx {team['age']}", title, count=1)


# ---------- copy written here (no LI Hockey recap) ----------
def where(game):
    loc = (game.get('location') or '').strip()
    if re.search(r'\brinx\b', loc, re.I):
        return 'at The Rinx'
    return f'at {loc}' if loc else ('at home' if game.get('venue') == 'Home' else 'on the road')


def fallback_card(game, team, record=''):
    """Score-only copy (no box score)."""
    m = SCORE.match(str(game.get('score') or '').replace(' ', ''))
    a, b = int(m[1]), int(m[2])
    # Schedules give the Rinx score first; make sure the result agrees.
    us, them = (max(a, b), min(a, b)) if game['result'] == 'W' else (min(a, b), max(a, b))
    if game['result'] == 'T':
        us, them = a, b
    opp = tidy_team(game['opponent'])
    seed = f"{sheet_iso(game.get('date', '')) or game.get('date', '')}|{opp}"
    return write(team, us, them, game['opponent'], opp, seed, where(game), record=record,
                 iso=sheet_iso(game.get('date', '')))


def league_record(key, iso):
    """'The win lifts ... ' sentence from the team's league schedule: the
    record through this game and the winning streak it extends."""
    games = []
    for g in read(f'schedule-{key}.json').get('games', []):
        day = sheet_iso(g.get('date', ''))
        if day and g.get('result') in ('W', 'L', 'T'):
            games.append((day, g['result']))
    games.sort()
    upto = [r for d, r in games if d <= iso]
    if not upto or not any(d == iso for d, _ in games):
        return ''
    w, l, t = upto.count('W'), upto.count('L'), upto.count('T')
    streak = 0
    for r in reversed(upto):
        if r != 'W':
            break
        streak += 1
    rec = f"{w}-{l}{f'-{t}' if t else ''}"
    if upto[-1] != 'W':
        return ''
    if streak >= 3:
        return f"That's {NUMBER_WORDS.get(streak, streak)} straight league wins, and {a_or_an(rec)} {rec} record."
    return f'The win moves Rinx to {rec} in league play.'


def sides(detail):
    rinx = next(t for t in detail['teams'] if 'rinx' in t['name'].lower())
    return rinx, next(t for t in detail['teams'] if t is not rinx)


def has_lines(detail):
    """True when a box score has goals by period (GameSheet's scoresheet)."""
    return len(detail.get('teams') or []) == 2 and all(t.get('periods') for t in detail['teams'])


def has_box(detail):
    """True when a box score detail names Rinx's scorers or goalies."""
    try:
        rinx, _ = sides(detail)
    except (StopIteration, KeyError, TypeError):
        return False
    return len(detail.get('teams') or []) == 2 and bool(rinx.get('skaters') or rinx.get('goalies'))


def tournament_card(detail, team, event_name, short_event, record, first):
    rinx, opp = sides(detail)
    w, l, t = record
    context = f'to open {event_name}' if first else f"to improve to {w}-{l}{f'-{t}' if t else ''} at {event_name}"
    venue = (detail.get('venue') or '').strip()
    seed = f"{detail.get('isoDate')}|{opp['name']}"
    return story(detail, team, opp['name'], tidy_team(opp['name']), seed,
                 where({'location': venue, 'venue': 'Away'}), NAMES, context)


def exhibition_card(detail, team):
    """A hand-kept exhibition box score (data/boxscores-exhibition-<team>.json)."""
    rinx, opp = sides(detail)
    opp_name = tidy_team(opp['name'])
    outdoor = re.search(r'outdoor', ' '.join(detail.get('info') or []), re.I)
    venue = (detail.get('venue') or '').strip()
    # The opponent's own rink ("Beaver Dam Winter Sports Club" at Beaver Dam) reads as "on the road".
    place = where({'location': '' if opp_name.lower() in venue.lower() else venue, 'venue': 'Away'})
    seed = f"{detail.get('isoDate')}|{opp['name']}"
    return story(detail, team, opp['name'], opp_name, seed,
                 f"in {'an outdoor' if outdoor else 'an'} exhibition {place}", NAMES)


def league_card(detail, team, key, opponent, home):
    """A league game with a box score (LI Hockey's, or the team's own)."""
    rinx, opp = sides(detail)
    opp_name = tidy_team(opponent or opp['name'])
    venue = (detail.get('venue') or '').strip()
    seed = f"{detail.get('isoDate')}|{opp_name}"
    record = league_record(key, detail.get('isoDate'))
    return story(detail, team, opponent or opp['name'], opp_name, seed,
                 where({'location': venue, 'venue': 'Home' if home else 'Away'}), NAMES, record=record)


def rinx_away(detail):
    """Teams are [away, home]: True when Rinx is listed first."""
    teams = detail.get('teams') or []
    return bool(teams) and 'rinx' in teams[0]['name'].lower()


def card(team, iso, time, title, body, link, source):
    return {'age': team['age'], 'iso': iso, 'time': time, 'date': long_date(iso),
            'title': title, 'body': body, 'link': link, 'source': source}


def register_games():
    """Every game each team has played, so themed lines rotate in date order."""
    for key, team in TEAMS.items():
        for g in read(f'schedule-{key}.json').get('games', []):
            register(team['age'], g.get('opponent'), sheet_iso(g.get('date', '')))
        feeds = [f'boxscores-exhibition-{key}.json', f'boxscores-league-{key}.json'] + \
            [f'boxscores-{e[0]}.json' for e in team['events']]
        for feed in feeds:
            for g in read(feed).get('games', []):
                d = g.get('detail') or {}
                opp = next((t['name'] for t in d.get('teams') or [] if 'rinx' not in t['name'].lower()), '')
                register(team['age'], g.get('opponent') or opp, d.get('isoDate'))


def build():
    corrections = read('lihockey-corrections.json')
    cards = []
    register_games()
    for key, team in TEAMS.items():
        seen = []  # (iso, score) of games already carded for this team

        def taken(iso, score):
            return (iso, score) in seen

        # League games the team reported itself (they win over LI Hockey's,
        # unless the team's has no player stats and LI Hockey's does)
        lih_boxed = {(g.get('detail') or {}).get('isoDate') for g in read(f'stats-lihockey-{key}.json').get('games', [])
                     if has_box(g.get('detail') or {})}
        by_hand = []
        for g in read(f'boxscores-league-{key}.json').get('games', []):
            d = g.get('detail') or {}
            if not d.get('isoDate') or d.get('status') != 'Final' or not (has_box(d) or has_lines(d)):
                continue
            if not has_box(d) and d['isoDate'] in lih_boxed:
                continue
            rinx, opp = sides(d)
            title, body = league_card(d, team, key, g.get('opponent') or opp['name'], not rinx_away(d))
            cards.append(card(team, d['isoDate'], clock(d.get('time', '')), title, body,
                              f"/box-score?event=league-{key}&game={g['id']}", 'team'))
            seen.append((d['isoDate'], f"{rinx['total']}-{opp['total']}"))
            by_hand.append({'date': g.get('date', ''), 'opponent': g.get('opponent') or opp['name']})

        # League games with LI Hockey recaps / box scores
        fixes = corrections.get(key, {})
        for g in read(f'stats-lihockey-{key}.json').get('games', []):
            d = g.get('detail') or {}
            iso = d.get('isoDate')
            if not iso or g.get('result') not in ('W', 'L', 'T'):
                continue
            day = {'date': datetime.strptime(iso, '%Y-%m-%d').strftime('%b %d, %Y'), 'opponent': g.get('opponent', '')}
            if any(same_game(day, h) for h in by_hand):
                continue
            recap = d.get('recap') or {}
            avoid = list((fixes.get(str(g['id'])) or {}).get('skaters', {}))
            body = shorten(recap.get('lead') or '', team, avoid)
            # LI Hockey's recap supplies the story; the headline is ours, about the team.
            title = ''
            m = SCORE.match(str(g.get('score') or '').replace(' ', ''))
            if body and m:
                title = headline(team, int(m[1]), int(m[2]), g.get('opponent', ''), tidy_team(g.get('opponent', '')), iso)
            elif body:
                title = title_with_age(tidy_text(recap.get('title') or '', team), team)
            if not body and has_box(d):
                title, body = league_card(d, team, key, g.get('opponent', ''), g.get('home'))
            elif not body:
                title, body = fallback_card({'opponent': g.get('opponent', ''), 'score': g.get('score', ''),
                                             'result': g['result'], 'location': d.get('venue', ''),
                                             'venue': 'Home' if g.get('home') else 'Away',
                                             'date': day['date']}, team,
                                            league_record(key, iso))
            cards.append(card(team, iso, clock(' '.join(d.get('info') or [])), title, body,
                              f"/box-score?team={key}&game={g['id']}", 'lihockey'))
            seen.append((iso, g.get('score')))

        # Other league games, from GameSheet's scoresheet (scores and shots by period)
        for g in read(f'boxscores-gamesheet-{key}.json').get('games', []):
            d = g.get('detail') or {}
            iso = d.get('isoDate')
            if not iso or not d.get('status', '').startswith('Final') or not has_lines(d):
                continue
            rinx, opp = sides(d)
            day = {'date': datetime.strptime(iso, '%Y-%m-%d').strftime('%b %d, %Y'), 'opponent': g.get('opponent', '')}
            if any(c['iso'] == iso and c['age'] == team['age'] for c in cards) or any(same_game(day, h) for h in by_hand):
                continue
            title, body = league_card(d, team, key, g.get('opponent') or opp['name'], not rinx_away(d))
            cards.append(card(team, iso, clock(d.get('time', '')), title, body,
                              f"/box-score?event=gamesheet-{key}&game={g['id']}", 'gamesheet'))
            seen.append((iso, f"{rinx['total']}-{opp['total']}"))

        # Tournament games with GameSheet box scores
        for event_key, event_name, short_event in team['events']:
            games = sorted((g for g in read(f'boxscores-{event_key}.json').get('games', []) if (g.get('detail') or {}).get('isoDate')),
                           key=lambda g: (g['detail']['isoDate'], clock(g['detail'].get('time', ''))))
            w = l = t = 0
            for i, g in enumerate(games):
                d = g['detail']
                rinx = next(x for x in d['teams'] if 'rinx' in x['name'].lower())
                opp = next(x for x in d['teams'] if x is not rinx)
                us, them = int(rinx['total']), int(opp['total'])
                w, l, t = w + (us > them), l + (us < them), t + (us == them)
                title, body = tournament_card(d, team, event_name, short_event, (w, l, t), i == 0)
                cards.append(card(team, d['isoDate'], clock(d.get('time', '')), title, body,
                                  f"/box-score?event={event_key}&game={g['id']}", 'gamesheet'))
                seen.append((d['isoDate'], f'{us}-{them}'))

        # Exhibition games the team reported, with hand-kept box scores
        for g in read(f'boxscores-exhibition-{key}.json').get('games', []):
            d = g.get('detail') or {}
            if not d.get('isoDate') or d.get('status') != 'Final':
                continue
            title, body = exhibition_card(d, team)
            rinx = next(x for x in d['teams'] if 'rinx' in x['name'].lower())
            opp = next(x for x in d['teams'] if x is not rinx)
            cards.append(card(team, d['isoDate'], clock(d.get('time', '')), title, body,
                              f"/box-score?event=exhibition-{key}&game={g['id']}", 'exhibition'))
            seen.append((d['isoDate'], f"{rinx['total']}-{opp['total']}"))

        # Everything else in the schedule feeds (once per game)
        feeds = [f'schedule-{key}.json'] + [f'schedule-{e[0]}.json' for e in team['events']]
        for feed in feeds:
            for g in read(feed).get('games', []):
                iso = sheet_iso(g.get('date', ''))
                score = str(g.get('score') or '').replace(' ', '')
                if not iso or g.get('result') not in ('W', 'L', 'T') or not SCORE.match(score) or taken(iso, score):
                    continue
                if any(c['iso'] == iso and c['age'] == team['age'] and same_game(g, {'date': g['date'], 'opponent': g['opponent']})
                       and c['source'] != 'fallback' and score in c['title'] + c['body'] for c in cards):
                    continue
                record = league_record(key, iso) if feed == f'schedule-{key}.json' else ''
                title, body = fallback_card(g, team, record)
                cards.append(card(team, iso, clock(g.get('time', '')), title, body, '', 'fallback'))
                seen.append((iso, score))

    cards.sort(key=lambda c: (c['iso'], c['time'] or '00:00'), reverse=True)
    return cards


def main():
    cards = build()
    out = DATA / 'game-news.json'
    body = {'type': 'game-news', 'cards': cards}
    old = read('game-news.json')
    if old == body:
        print(f'game news: no changes ({len(cards)} cards)')
        return
    out.write_text(json.dumps(body, indent=1, ensure_ascii=False) + '\n')
    print(f'game news: {len(cards)} cards')


if __name__ == '__main__':
    main()
