#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MACROTRACKR  —  Vaporwave Nutrient OS"""

import json
import math
import os
import re
from datetime import date, datetime
from pathlib import Path

if os.name == 'nt':
    os.system('')

# ── PALETTE  ·  Vaporwave / Frutiger Aero (256-color) ────────
def _c(n):  return f'\033[38;5;{n}m'

R      = '\033[0m'
B      = '\033[1m'
DIM    = '\033[2m'

PINK   = _c(213)   # rose
PURP   = _c(183)   # soft plum
LAVEN  = _c(147)   # lavender  (UI chrome / borders)
CYAN   = _c(159)   # pale turquoise
TEAL   = _c(123)   # vivid cyan
BLUE   = _c(117)   # sky blue
MINT   = _c(157)   # pale mint
LIME   = _c(120)   # lime
GOLD   = _c(229)   # champagne
WHITE  = _c(255)   # near white
SILVER = _c(252)   # silver
SLATE  = _c(246)   # slate labels
MUTED  = _c(241)   # dim descriptions
DKGRAY = _c(237)   # dark (empty bar)
SALMON = _c(210)   # warm red/over-limit
PEACH  = _c(215)   # peach/warning

# ── BOX ENGINE ───────────────────────────────────────────────
W  = 70   # full inner width
LC = 38   # left-col inner  (LC + 1 + RC == W)
RC = 31   # right-col inner

def _sa(s):      return re.sub(r'\033\[[^m]*m', '', s)
def _vl(s):      return len(_sa(s))
def _p(s, w):    return s + ' ' * max(0, w - _vl(s))

def row(content, bc=LAVEN):
    return f"  {bc}│{R}{_p(content, W)}{bc}│{R}"

def row2(left, right, bc=LAVEN):
    return f"  {bc}│{R}{_p(left, LC)}{bc}│{R}{_p(right, RC)}{bc}│{R}"

def top():    return f"  {LAVEN}╭{'─'*W}╮{R}"
def bot():    return f"  {LAVEN}╰{'─'*W}╯{R}"
def mid():    return f"  {LAVEN}├{'─'*W}┤{R}"
def stop():   return f"  {LAVEN}├{'─'*LC}┬{'─'*RC}┤{R}"
def sbot():   return f"  {LAVEN}├{'─'*LC}┴{'─'*RC}┤{R}"
def blank():  return row('')
def blank2(): return row2('', '')

# ── DONUT CHART ──────────────────────────────────────────────
_DW, _DH = 21, 9    # donut canvas size
_CX, _CY = 10.0, 4.0
_AR       = 0.40    # terminal aspect-ratio correction
_OR       = 9.5     # outer radius (col units)
_IR       = 4.0     # inner radius (hole)

def _donut(pct):
    if pct < 0.75:  fill = CYAN
    elif pct < 1.0: fill = PEACH
    else:           fill = SALMON

    grid = []
    for ry in range(_DH):
        row_cells = []
        for rx in range(_DW):
            dx   = rx - _CX
            dy   = (ry - _CY) / _AR
            dist = math.sqrt(dx * dx + dy * dy)
            if _IR <= dist <= _OR:
                ang  = math.atan2(dy, dx)
                norm = (ang + math.pi / 2) / (2 * math.pi)
                if norm < 0:
                    norm += 1
                row_cells.append(f"{fill}█{R}" if norm < pct else f"{DKGRAY}░{R}")
            else:
                row_cells.append(' ')
        grid.append(row_cells)

    # overlay center text (only over hole cells)
    def _place(r, text, col):
        start = _DW // 2 - len(text) // 2
        for i, ch in enumerate(text):
            ci = start + i
            if 0 <= ci < _DW and grid[r][ci] == ' ':
                grid[r][ci] = f"{col}{B}{ch}{R}"

    pct_str = f"{min(int(pct * 100), 999)}%"
    _place(3, pct_str,  GOLD if pct < 1.0 else SALMON)
    _place(4, '─────',  MUTED)
    _place(5, 'INTAKE', SLATE)

    return [''.join(cells) for cells in grid]

# ── PROGRESS BAR ─────────────────────────────────────────────
def _bar(cur, total, w=48):
    pct  = min(cur / total, 1.0) if total else 0
    fill = int(pct * w)
    col  = CYAN if pct < 0.60 else (GOLD if pct < 0.85 else (PEACH if pct < 1.0 else SALMON))
    return f"{col}{'█' * fill}{R}{DKGRAY}{'░' * (w - fill)}{R}", int(pct * 100)

# ── DATA LAYER ───────────────────────────────────────────────
_DATA = Path.home() / '.macro_tracker.json'

ACTS = {
    '1': ('SEDENTARY',          1.200, 'desk job, little/no exercise'),
    '2': ('LIGHTLY ACTIVE',     1.375, 'light exercise 1–3×/week'),
    '3': ('MODERATELY ACTIVE',  1.550, 'moderate exercise 3–5×/week'),
    '4': ('VERY ACTIVE',        1.725, 'hard training 6–7×/week'),
    '5': ('EXTRA ACTIVE',       1.900, 'physical job + daily training'),
}

def _load():
    if _DATA.exists():
        d = json.loads(_DATA.read_text())
        _migrate(d)
        return d
    return {'stats': None, 'days': {}}

def _migrate(d):
    s = d.get('stats')
    if s and 'weight_kg' not in s:
        # old format stored raw imperial values in metric fields — fix it
        s['weight_kg']   = round(s.get('weight', 70) * 0.453592, 1)
        s['weight_lbs']  = s.get('weight', 70)
        s['height_cm']   = round(s.get('height', 170) * 2.54, 1)
        ft = int(s['height_cm'] / 30.48)
        ins = round((s['height_cm'] - ft * 30.48) / 2.54)
        s['height_disp'] = f"{ft}′{ins}″"

def _save(d):
    _DATA.write_text(json.dumps(d, indent=2))

def _today():
    return date.today().isoformat()

def _tdee(s):
    bmr = (10 * s['weight_kg'] + 6.25 * s['height_cm']
           - 5 * s['age'] + (5 if s['gender'] == 'M' else -161))
    return int(bmr * ACTS[s['activity']][1])

def _pgoal(s):
    return int(s['weight_kg'] * 1.8)

# ── SCREEN: DASHBOARD ────────────────────────────────────────
def draw(data):
    os.system('cls' if os.name == 'nt' else 'clear')
    stats  = data.get('stats')
    meals  = data.get('days', {}).get(_today(), {}).get('meals', [])
    t_cal  = sum(m['calories'] for m in meals)
    t_prot = sum(m['protein']  for m in meals)
    ts     = datetime.now().strftime('%Y-%m-%d  %H:%M')

    print()
    print(top())
    print(row(f" {PINK}{B} M A C R O T R A C K R {R}  {PURP}Nutrient OS{R}  {MUTED}v2.0{R}"))
    print(row(f" {MUTED} ▸ {ts}  ·  {'System Ready' if stats else 'No Profile — Press [S]'}{R}"))
    print(row(f" {LAVEN}{DIM} ✦ ─────────────────────────────────────────────────────────── ✦ {R}"))

    if not stats:
        print(mid())
        print(blank())
        print(row(f"  {GOLD}✦  Welcome to MACROTRACKR{R}"))
        print(row(f"  {MUTED}   Press {WHITE}[S]{MUTED} to initialize your biometric profile.{R}"))
        print(blank())
    else:
        tdee_v  = _tdee(stats)
        pg      = _pgoal(stats)
        act     = ACTS[stats['activity']]
        lbs_d   = f"{stats.get('weight_lbs', round(stats['weight_kg'] * 2.205, 1))} lb"
        ht_d    = stats.get('height_disp', f"{stats['height_cm']:.0f} cm")
        rem_c   = tdee_v - t_cal
        rem_p   = pg - t_prot
        cpct    = min(t_cal / tdee_v, 1.0) if tdee_v else 0
        donut   = _donut(cpct)

        # ── two-column: biometrics | donut ───────────────────
        bio = [
            '',
            f" {SLATE} WEIGHT{R}  {WHITE}{lbs_d:<10}{R}{SLATE}HEIGHT{R}  {WHITE}{ht_d}{R}",
            f" {SLATE} AGE   {R}  {WHITE}{stats['age']:<10}{R}{SLATE}SEX  {R}  {WHITE}{'MALE' if stats['gender']=='M' else 'FEMALE'}{R}",
            f" {SLATE} MODE  {R}  {LIME}{act[0]}{R}",
            '',
            f" {SLATE} TDEE  {R}  {GOLD}{tdee_v:,} kcal{R}",
            f" {SLATE} PROT  {R}  {CYAN}{pg}g / day{R}",
            '',
            '',
        ]

        print(stop())
        print(row2(
            f"  {LAVEN}◈  {WHITE}{B}BIOMETRICS{R}",
            f"      {PURP}CALORIE RING{R}",
        ))
        for i in range(max(len(bio), len(donut))):
            left  = bio[i]  if i < len(bio)   else ''
            right = ('  ' + donut[i]) if i < len(donut) else ''
            print(row2(left, right))

        # legend rows
        c_leg = SALMON if rem_c < 0 else CYAN
        print(row2('', f"  {c_leg}█{R} {WHITE}{t_cal:,}{MUTED} kcal eaten{R}"))
        print(row2('', f"  {DKGRAY}░{R} {WHITE}{max(rem_c, 0):,}{MUTED} kcal left{R}"))
        print(blank2())
        print(sbot())

        # ── macro progress bars ───────────────────────────────
        print(row(f"  {LAVEN}◈  {WHITE}{B}MACROS TODAY{R}"))
        print(blank())

        cb, cp = _bar(t_cal, tdee_v)
        print(row(f"  {SLATE}CALORIES  {R}{cb}  {WHITE}{cp:3d}%{R}"))
        if rem_c >= 0:
            print(row(f"            {GOLD}{t_cal:,}{MUTED} / {WHITE}{tdee_v:,} kcal{MUTED}  ·  {MINT}{rem_c:,} remaining{R}"))
        else:
            print(row(f"            {GOLD}{t_cal:,}{MUTED} / {WHITE}{tdee_v:,} kcal{MUTED}  ·  {SALMON}{abs(rem_c):,} over limit ⚠{R}"))
        print(blank())

        pb, pp = _bar(t_prot, pg)
        print(row(f"  {SLATE}PROTEIN   {R}{pb}  {WHITE}{pp:3d}%{R}"))
        if rem_p > 0:
            print(row(f"            {CYAN}{t_prot}g{MUTED} / {WHITE}{pg}g{MUTED}  ·  {MINT}{rem_p}g remaining{R}"))
        else:
            print(row(f"            {CYAN}{t_prot}g{MUTED} / {WHITE}{pg}g{MUTED}  ·  {LIME}✦ Target hit!{R}"))

        print(blank())
        print(mid())

        # ── meal log ─────────────────────────────────────────
        print(row(f"  {LAVEN}◈  {WHITE}{B}MEAL LOG{R}  {MUTED}{_today()}{R}"))
        print(blank())

        if not meals:
            print(row(f"  {MUTED}  No meals logged today. Press {WHITE}[A]{MUTED} to add one.{R}"))
        else:
            SEP = '─' * 52
            print(row(f"  {MUTED}  {'#':<3}  {'NAME':<28}  {'KCAL':>7}  {'PROT':>5}{R}"))
            print(row(f"  {MUTED}  {SEP}{R}"))
            for i, m in enumerate(meals, 1):
                name = m['name'][:28]
                print(row(
                    f"  {PURP}  {i:<3}{R}"
                    f"  {WHITE}{name:<28}{R}"
                    f"  {GOLD}{m['calories']:>7,}{R}"
                    f"  {CYAN}{m['protein']:>4}g{R}"
                ))
            print(row(f"  {MUTED}  {SEP}{R}"))
            print(row(
                f"  {MUTED}  {'':3}  {SLATE}{'TOTAL':<28}{R}"
                f"  {GOLD}{t_cal:>7,}{R}"
                f"  {CYAN}{t_prot:>4}g{R}"
            ))
        print(blank())
        print(mid())

    # ── command bar ──────────────────────────────────────────
    print(row(
        f"  {GOLD}[A]{R} Add  "
        f"{GOLD}[D]{R} Delete  "
        f"{GOLD}[R]{R} Reset Day  "
        f"{GOLD}[S]{R} Setup  "
        f"{GOLD}[Q]{R} Quit"
    ))
    print(bot())
    print()

# ── SCREEN: SETUP ────────────────────────────────────────────
def setup(data):
    os.system('cls' if os.name == 'nt' else 'clear')
    print()
    print(top())
    print(row(f"  {PINK}{B}BIOMETRIC INITIALIZATION{R}"))
    print(row(f"  {MUTED}Calibrate the nutrient matrix with your stats.{R}"))
    print(mid())

    def ask(label, hint=''):
        h = f" {MUTED}({hint}){R}" if hint else ''
        return input(f"  {LAVEN}│{R}  {GOLD}{label}{h}: {R}")

    try:
        print(blank())
        print(row(f" {LAVEN}◈  {WHITE}BODY STATS{R}"))
        weight_lbs = float(ask('WEIGHT', 'lbs  e.g. 185'))
        feet       = int(ask('HEIGHT — feet', 'e.g. 5'))
        inches     = float(ask('HEIGHT — inches', 'e.g. 9 for 5′9″'))
        age        = int(ask('AGE', 'years'))
        g_raw      = ask('GENDER', 'M / F').strip().upper()
        gender     = 'M' if g_raw.startswith('M') else 'F'

        print(blank())
        print(row(f" {LAVEN}◈  {WHITE}ACTIVITY LEVEL{R}"))
        for k, (name, _, desc) in ACTS.items():
            print(row(f"  {GOLD}[{k}]{R}  {WHITE}{name:<20}{R}  {MUTED}{desc}{R}"))
        act = ask('SELECT', '1–5').strip()
        if act not in ACTS:
            act = '3'

        wkg  = round(weight_lbs * 0.453592, 1)
        hcm  = round(feet * 30.48 + inches * 2.54, 1)
        hd   = f"{feet}′{int(inches)}″"

        data['stats'] = {
            'weight_kg':   wkg,
            'weight_lbs':  weight_lbs,
            'height_cm':   hcm,
            'height_disp': hd,
            'age':         age,
            'gender':      gender,
            'activity':    act,
        }
        _save(data)

        tdee_v = _tdee(data['stats'])
        pg     = _pgoal(data['stats'])
        print(blank())
        print(row(f"  {LIME}✦  Profile saved!{R}"))
        print(row(f"  {SLATE}Daily target{R}  {GOLD}{tdee_v:,} kcal{R}  {SLATE}·  Protein goal{R}  {CYAN}{pg}g{R}"))
        print(blank())
        print(bot())
        input(f"\n  {MUTED}Press ENTER to return…{R} ")
    except (ValueError, EOFError, KeyboardInterrupt):
        print(blank())
        print(row(f"  {SALMON}Setup cancelled — no changes saved.{R}"))
        print(bot())
        input(f"\n  {MUTED}Press ENTER to return…{R} ")

# ── SCREEN: ADD MEAL ─────────────────────────────────────────
def add_meal(data):
    os.system('cls' if os.name == 'nt' else 'clear')
    print()
    print(top())
    print(row(f"  {PINK}{B}LOG A MEAL{R}"))
    print(row(f"  {MUTED}Add food to today's intake — {_today()}{R}"))
    print(mid())

    def ask(label, hint=''):
        h = f" {MUTED}({hint}){R}" if hint else ''
        return input(f"  {LAVEN}│{R}  {GOLD}{label}{h}: {R}")

    try:
        print(blank())
        name  = ask('MEAL NAME', 'e.g. Grilled Chicken & Rice').strip()
        cals  = int(ask('CALORIES', 'kcal'))
        prot  = int(ask('PROTEIN',  'grams'))

        day = data.setdefault('days', {}).setdefault(_today(), {'meals': []})
        day['meals'].append({'name': name, 'calories': cals, 'protein': prot})
        _save(data)

        print(blank())
        print(row(f"  {LIME}✦  Logged:{R}  {WHITE}{name}{R}"))
        print(row(f"  {GOLD}{cals:,} kcal{R}  {MUTED}·{R}  {CYAN}{prot}g protein{R}"))
        print(blank())
        print(bot())
        input(f"\n  {MUTED}Press ENTER to return…{R} ")
    except (ValueError, EOFError, KeyboardInterrupt):
        print(blank())
        print(row(f"  {SALMON}Cancelled — meal not saved.{R}"))
        print(bot())
        input(f"\n  {MUTED}Press ENTER to return…{R} ")

# ── SCREEN: DELETE MEAL ──────────────────────────────────────
def delete_meal(data):
    meals = data.get('days', {}).get(_today(), {}).get('meals', [])
    if not meals:
        print(f"\n  {MUTED}No meals to delete today.{R}")
        input(f"\n  {MUTED}Press ENTER to return…{R} ")
        return
    draw(data)
    try:
        raw = input(f"  {GOLD}Enter meal # to delete (0 to cancel):{R} ").strip()
        idx = int(raw) - 1
        if 0 <= idx < len(meals):
            removed = meals.pop(idx)
            _save(data)
            print(f"\n  {LIME}✦  Removed:{R}  {WHITE}{removed['name']}{R}")
        elif int(raw) != 0:
            print(f"\n  {SALMON}Invalid selection.{R}")
    except (ValueError, EOFError, KeyboardInterrupt):
        pass
    input(f"\n  {MUTED}Press ENTER to return…{R} ")

# ── SCREEN: RESET DAY ────────────────────────────────────────
def reset_day(data):
    try:
        c = input(f"\n  {SALMON}Reset ALL meals for {_today()}? {GOLD}[Y/N]{R}: ").strip().upper()
        if c == 'Y':
            data.setdefault('days', {})[_today()] = {'meals': []}
            _save(data)
            print(f"  {LIME}✦  Today's meals cleared.{R}")
        else:
            print(f"  {MUTED}Cancelled.{R}")
    except (EOFError, KeyboardInterrupt):
        pass
    input(f"\n  {MUTED}Press ENTER to return…{R} ")

# ── MAIN LOOP ────────────────────────────────────────────────
def main():
    data = _load()
    while True:
        draw(data)
        try:
            cmd = input(f"  {LAVEN}›{R} ").strip().upper()
        except (EOFError, KeyboardInterrupt):
            cmd = 'Q'
        if   cmd == 'Q': break
        elif cmd == 'S': setup(data)
        elif cmd == 'A': add_meal(data)
        elif cmd == 'D': delete_meal(data)
        elif cmd == 'R': reset_day(data)

    os.system('cls' if os.name == 'nt' else 'clear')
    print(f"\n  {PURP}MACROTRACKR{R}  {MUTED}· session ended ·{R}\n")

if __name__ == '__main__':
    main()
