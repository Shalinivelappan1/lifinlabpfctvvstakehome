"""Day One Offer: role play lab (Personal Finance, PGP HR).
Committees design an ₹18 lakh CTC offer; joinees copy the offer letter line by line,
see their real monthly take-home, apply life events and score every offer.
The Brief tab holds the company story, committee roles and persona cards; the instructor releases the life events.
Includes the Smart Budget tracker: savings goal, expense ratio, 50/30/20 check, insights, health and alignment scores.
Run:  streamlit run app.py
"""
import io
import threading
from datetime import date, datetime

import altair as alt
import pandas as pd
import streamlit as st

HEAD, PT, SD = 18_00_000, 2_500, 75_000
PF_CAP = 36_000  # 12% of the ₹25,000 monthly wage ceiling (in force since 17 Sep 2026) x 12 months
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
NAVY, ORANGE, RED, GREEN, TEAL, BROWN = "#213a8f", "#e3681b", "#c0392b", "#1d7a46", "#1f8a8a", "#8a5a2b"

st.set_page_config(page_title="Day One Offer role play", layout="wide")
st.markdown(f"""<style>
h1,h2,h3{{color:{NAVY}}}
.strip{{background:{ORANGE};color:#fff;font-weight:700;padding:8px 14px;border-radius:8px;margin-bottom:8px}}
.big{{font-size:2.2rem;font-weight:800;color:{NAVY};line-height:1}}
.ok{{color:{GREEN};font-weight:600}} .no{{color:{RED};font-weight:700}}
.call{{border-left:4px solid {ORANGE};padding:8px 14px;background:#f6f7fc;border-radius:6px}}
.row{{display:grid;grid-template-columns:13em 1fr 7em;gap:8px;align-items:center;font-size:15px;padding:2px 0}}
.bar{{height:20px;border-radius:4px}}
.credit{{font-size:14px;color:#566086;margin-top:-6px}}
.stk{{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;text-align:center;font-size:12px;line-height:1.2}}
.stk div{{padding:4px}} .lock{{filter:grayscale(1);opacity:.35}}
.lvl{{background:{NAVY};color:#fff;border-radius:12px;padding:10px 12px;margin-bottom:8px}}
.lvl b{{font-size:20px;display:block}}
[data-testid="stMetricValue"],[data-testid="stMetricValue"] *{{font-size:1.45rem;white-space:normal;overflow:visible;text-overflow:clip}}
[data-testid="stCheckbox"] label *{{white-space:normal;overflow:visible;text-overflow:clip}}
.card{{border:1px solid #d5daea;border-top:5px solid var(--c);border-radius:10px;padding:12px 16px;margin-bottom:14px}}
.card h4{{margin:0 0 6px;padding:0;color:var(--c);font-size:1.15rem}} .card p{{margin:4px 0;font-size:15px}}
.foot{{text-align:center;color:#566086;font-size:13px;padding:24px 0 8px;border-top:1px solid #e3e6f2;margin-top:30px}}
</style>""", unsafe_allow_html=True)
CREDIT = "Designed by Dr. Shalini Velappan, IIM Tiruchirappalli · LiFin Labs (lifinlab.com)"


# ---------- calculations ----------
def slab_tax(t):
    tax, lo = 0.0, 0
    for hi, r in [(4e5, 0), (8e5, .05), (12e5, .10), (16e5, .15), (20e5, .20), (24e5, .25), (float("inf"), .30)]:
        if t > lo:
            tax += (min(t, hi) - lo) * r
        lo = hi
    return tax


def income_tax(income):
    """New regime FY 2026-27: ₹75,000 standard deduction, rebate up to ₹12 lakh, marginal relief, 4% cess."""
    t = max(0, income - SD)
    if t <= 12_00_000:
        return 0.0
    return min(slab_tax(t), t - 12_00_000) * 1.04


def build(o, special=None):
    pf = min(PF_CAP, o["B"] * .12) if o["pf"] == "cap" else o["B"] * .12
    gr = int(o["B"] * .0481)
    S = special if special is not None else HEAD - (o["B"] + o["H"] + pf + gr + o["V"] + o["J"] + o["R"] + o["T"] + o["E"])
    F = o["B"] + o["H"] + S + pf + gr
    cash = o["B"] + o["H"] + S
    tf = income_tax(cash)
    inh = (cash - pf - PT - tf) / 12
    head = F + o["V"] + o["J"] + o["R"] + o["T"] + o["E"]
    return dict(o, pf=pf, gr=gr, S=S, F=F, cash=cash, tf=tf, inh=inh, head=head)


def split_bonus_tax(cash, joining, variable, joined):
    """Extra tax on each bonus, in the tax year (Apr-Mar) in which it is paid.
    Joining bonus: the year of joining, when only part of the year's salary is earned.
    Variable pay: next April, on top of a full year's salary."""
    months = 12 - (MONTHS.index(joined) - 3) % 12  # months worked in the first tax year: Apr 12, Jul 9, Mar 1
    first = cash * months / 12
    return (income_tax(first + joining) - income_tax(first), income_tax(cash + variable) - income_tax(cash))


def bonus_tax(p, payout, joined):
    """Returns total bonuses, tax on the joining bonus, tax on the variable pay."""
    tj, tv = split_bonus_tax(p["cash"], p["J"], p["V"] * payout, joined)
    return p["V"] * payout + p["J"], tj, tv


def april_month(joined):
    """Month of employment in which the next April falls (Jul joiner: 10)."""
    return (3 - MONTHS.index(joined)) % 12 + 1


def format_inr(n):
    s, neg = str(abs(int(n))), n < 0
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("−" if neg else "") + s


def inr(n):
    r = round(n)
    return ("−₹" if r < 0 else "₹") + format_inr(abs(r))


def offer_inputs(prefix, defaults):
    c1, c2 = st.columns(2)
    o = {}
    o["B"] = c1.number_input("Basic", 0, HEAD, defaults["B"], 5000, key=prefix + "B")
    o["H"] = c2.number_input("HRA", 0, HEAD, defaults["H"], 5000, key=prefix + "H")
    o["pf"] = c1.selectbox("Employer PF", ["full", "cap"], format_func=lambda x: "12% of Basic (full)" if x == "full" else "Capped at ₹3,000 a month", key=prefix + "pf")
    o["V"] = c2.number_input("Variable pay (target, paid next April)", 0, HEAD, defaults["V"], 5000, key=prefix + "V")
    o["J"] = c1.number_input("Joining bonus", 0, HEAD, defaults["J"], 5000, key=prefix + "J")
    o["C"] = c2.selectbox("Clawback if the joinee leaves within", [0, 6, 12], index=2, format_func=lambda m: "No clawback" if m == 0 else f"{m} months", key=prefix + "C")
    o["R"] = c1.number_input("Relocation", 0, HEAD, defaults["R"], 5000, key=prefix + "R")
    o["T"] = c2.number_input("Retention bonus (after 24 months)", 0, HEAD, defaults["T"], 5000, key=prefix + "T")
    o["E"] = c1.number_input("ESOP grant value (4-year vesting)", 0, HEAD, defaults["E"], 5000, key=prefix + "E")
    return o, c2


SAMPLE = dict(B=6_75_000, H=2_70_000, V=1_50_000, J=1_50_000, R=50_000, T=1_00_000, E=0)

# ---------- header ----------


@st.cache_resource
def class_board():
    """Shared by every student session on this app, kept in server memory only (empties when the app restarts)."""
    return {"lock": threading.RLock(), "rooms": {}}


BOARD = class_board()


def room_data(code):
    with BOARD["lock"]:
        return BOARD["rooms"].setdefault(code, {"offers": {}, "scores": {}, "xp": {}, "subs": {}, "events": False, "created": datetime.now()})


with st.sidebar:
    st.markdown("**Class room**")
    room = st.text_input("Room code (from your instructor)", key="room", placeholder="e.g. HR-A").strip().upper()
    group = st.text_input("Group name or number", key="r_group", placeholder="e.g. Group 7").strip()
    if room:
        st.caption(f"Connected to room {room}" + (f" as {group}" if group else " · add your group name to submit scores"))
    else:
        st.caption("Enter the room code to publish offers, load offers and see the class leaderboard.")
    start = st.selectbox("Joining month", MONTHS, index=6, key="cal_start",
                         help="Decides which tax year the joining bonus falls in, and when April's variable pay arrives.")
    st.divider()

st.title("Day One Offer · role play lab")
st.markdown(f'<div class="credit">{CREDIT}</div>', unsafe_allow_html=True)
st.write("Vettri Consumer Tech is hiring 12 HR Management Trainees with an ₹18 lakh headline CTC. "
         "Committees design the offer. Joinees find out what it puts in the bank, and decide which offer wins.")
st.markdown('<div class="strip">Comp and Ben asks what the offer costs. Personal Finance asks what it pays.</div>', unsafe_allow_html=True)

tab_a, tab_c, tab_j, tab_b, tab_s, tab_r, tab_p, tab_m, tab_t, tab_i = st.tabs(["Brief", "Committee: design", "Joinee: live on it", "Budget", "Score the offers", "Reflect and submit", "My budget today", "My first salary", "Terms", "Instructor"])

# ---------- brief ----------
ROLES = [("CFO", NAVY, "More variable pay; a retention bonus or ESOPs; a small joining bonus.", "Fixed CTC no higher than the rules require.",
          "Every rupee of fixed pay is paid even in a bad year. Variable pay is paid only when we win.", "Can I budget on a bonus that may not come?"),
         ("Payroll Head", TEAL, "Basic at least 50% of fixed CTC; correct PF, gratuity and tax. You tell the room the monthly in-hand.", "Any rule broken: you must stop the committee.",
          "Before we agree on anything, here's what that design puts in the bank each month.", "Why is the bank credit so much smaller than CTC ÷ 12?"),
         ("Campus and Retention Head", ORANGE, "A big headline; a joining bonus with a clawback; pay that comes after 24 months.", "The headline must stay ₹18 lakh.",
          "Rivals are offering ₹20 lakh headlines. And last year 35% left; a clawback keeps them for a year.", "What does leaving at month 10 cost me?")]
CARDS = {  # persona key: (colour, life, money facts, what you push for, your line)
    "Kavin, 25 · fresher": (NAVY, "From Madurai; first in his family at an IIM.",
                            "Education loan of ₹20 lakh: EMI about ₹25,900 from month 7. Sends ₹10,000 a month home. Rent ₹25,000.",
                            "The biggest steady monthly pay, and no clawback trap.", "My EMI starts in month seven whether or not the bonus comes."),
    "Fathima, 28 · ex-HR executive": (TEAL, "Joined IIM after 3 years in HR; wants a long career at Vettri.",
                                      "₹4 lakh of savings, no loan. Rent ₹20,000. Comfortable with some risk.",
                                      "A retention bonus or ESOPs; happy to trade some fixed pay for them.", "I've had a salary before. I'll stay if staying pays."),
    "Rohan, 24 · fresher": (ORANGE, "Parents paid the fees. Loves travel; a startup's HR head is already calling.",
                            "No education loan. Wants a car (EMI ₹15,000 a month) and two trips a year. Rent ₹20,000. May leave in 12–18 months.",
                            "Maximum cash now: a big joining bonus, PF capped and no clawback.", "A joining bonus I have to give back isn't a bonus. It's a loan."),
    "Sowmya, 29 · married": (BROWN, "Spouse works. Planning to buy a flat in two years; wants family security.",
                             "The bank lends on her fixed salary only. Her share of rent is ₹15,000; she sets aside ₹30,000 a month for the flat. Needs good health cover for the family.",
                             "High fixed pay, full PF and gratuity; less interested in ESOPs.", "The bank doesn't count ESOPs or bonuses. Only fixed pay gets me the home loan."),
}


def card(title, colour, lines):
    st.markdown(f'<div class="card" style="--c:{colour}"><h4>{title}</h4>' + "".join(f"<p><b>{a}:</b> {b}</p>" for a, b in lines) + "</div>", unsafe_allow_html=True)


def play_persona(name):
    st.session_state["j_per"] = name


with tab_a:
    st.subheader("The company: Vettri Consumer Tech")
    st.write("Vettri (a fictional company in Bengaluru) wants a Day One slot on campus for **12 HR Management Trainees**, who will rotate through "
             "talent acquisition, compensation and benefits, and HR business partnering. The placement report needs a headline CTC of **₹18 lakh**.")
    st.write("Last year **35% of campus hires left within 18 months**, many to startups. In exit interviews they said the monthly salary felt nothing like the CTC. "
             "The CEO's brief: win the slot, keep people for at least two years, and be honest.")
    side = st.radio("Which side are you on?", ["Joinee: I live on the offer", "Committee: I design the offer"], horizontal=True, key="a_side")
    if side.startswith("Joinee"):
        who_a = st.selectbox("Your persona (your instructor assigns it)", list(CARDS) + ["Show all four"], key="a_per")
        shown = list(CARDS) if who_a == "Show all four" else [who_a]
        cs = st.columns(2) if len(shown) > 1 else [st.container()]
        for n, name in enumerate(shown):
            col, life, facts, push, says = CARDS[name]
            with cs[n % len(cs)]:
                card(name, col, [("Your life", life), ("Your money", facts), ("You push for", push), ("You might say", f"“{says}”")])
        if len(shown) == 1:
            st.button(f"Play as {who_a.split(',')[0]} in the Joinee tab", type="primary", on_click=play_persona, args=(who_a,), key="a_play")
            if st.session_state.get("j_per", list(CARDS)[0]) == who_a:
                st.caption(f"The Joinee tab is set to {who_a.split(',')[0]}. Go there and write your guess first.")
        st.markdown("**Stay in character:** answer every question as your persona would. Same offer, four different lives.")
    else:
        for col, (name, colour, argue, red, says, asks) in zip(st.columns(3), ROLES):
            with col:
                card(name, colour, [("You argue for", argue), ("Your red line", red), ("You might say", f"“{says}”"), ("What the joinee must ask", asks)])
        st.markdown("**Argue from your role, not from your own preference.** The committee designs, but the joinees' budgets decide which offer wins.")
        st.markdown("#### Rules every package must follow")
        st.dataframe(pd.DataFrame([("Headline CTC", "Exactly ₹18 lakh, shown in four buckets: fixed, variable, one-time, long-term"),
                                   ("Fixed CTC", "At least 65% of the headline (₹11.7 lakh)"),
                                   ("Basic", "At least 50% of fixed CTC (the labour codes' wage rule, simplified)"),
                                   ("Employer PF", "12% of Basic; may be capped at ₹3,000 a month"),
                                   ("Gratuity", "4.81% of Basic: in the CTC, paid only after 5 years"),
                                   ("Variable pay", "0–20% of fixed CTC, paid next April"),
                                   ("One-time", "Joining bonus up to ₹2 lakh (clawback optional); relocation up to ₹75,000"),
                                   ("Long-term", "ESOPs (vest over 4 years) and/or a retention bonus after 24 months")], columns=["Rule", "Detail"]), hide_index=True, width="stretch")
    st.markdown("#### How the role play runs")
    st.table(pd.DataFrame([("1 · Design and dream", "10 min", "Committee tab: design the offer", "Joinee tab: write your guess. Budget tab: plan your dream budget"),
                               ("2 · The offer call", "8 min", "Publish, then explain the offer in one minute", "Load the offer and check every line"),
                               ("3 · Life happens", "10 min", "Which part of your design caused this?", "Life events unlock in the Joinee tab: cope, cut, borrow, stay or switch"),
                               ("4 · Negotiation", "7 min", "Accept or reject, give a reason, republish", "Make one request"),
                               ("Score and reveal", "12 min", "Watch the leaderboard", "Score tab: score every offer, then submit")],
                              columns=["Round", "Time", "Committees", "Joinees"]).set_index("Round"))

# ---------- committee ----------
with tab_c:
    left, right = st.columns([1, 1.15], gap="large")
    with left:
        st.subheader("Design the ₹18 lakh offer")
        st.caption("Annual amounts in ₹. Special allowance balances automatically so the headline stays exactly ₹18,00,000.")
        o, c2 = offer_inputs("c_", SAMPLE)
        cno = c2.selectbox("Committee number", [1, 2, 3, 4, 5], key="c_no")
        p = build(o)
        rules = [
            (p["S"] >= 0, f"Special allowance is not negative ({inr(p['S'])})"),
            (p["F"] >= .65 * HEAD, f"Fixed CTC ≥ 65% of headline: {inr(p['F'])} vs ₹11,70,000"),
            (p["B"] >= .5 * p["F"] - 1, f"Basic ≥ 50% of fixed CTC (wage rule): {p['B'] / p['F']:.0%}" if p["F"] else "Basic ≥ 50% of fixed CTC"),
            (p["V"] <= .2 * p["F"] + 1, f"Variable ≤ 20% of fixed CTC: {p['V'] / p['F']:.0%}" if p["F"] else "Variable ≤ 20% of fixed CTC"),
            (p["J"] <= 2_00_000, "Joining bonus ≤ ₹2 lakh"),
            (p["R"] <= 75_000, "Relocation ≤ ₹75,000"),
        ]
        st.subheader("Rules check")
        for ok, t in rules:
            st.markdown(f'<span class="{"ok" if ok else "no"}">{"✓" if ok else "✗"} {t}</span>', unsafe_allow_html=True)
        bad = not all(r[0] for r in rules)
    with right:
        st.subheader("Payroll Head: what this design pays")
        vb, tj, tv = bonus_tax(p, 1, start)
        bt = tj + tv
        k1, k2, k3 = st.columns(3)
        k1.metric("Monthly in-hand", inr(p["inh"]))
        k2.metric("Tax on fixed pay (year)", inr(p["tf"]))
        k3.metric("Extra tax when bonuses arrive", inr(bt))
        buckets = pd.DataFrame({"Bucket": ["Fixed", "Variable", "One-time", "Long-term"],
                                "₹ lakh": [p["F"] / 1e5, p["V"] / 1e5, (p["J"] + p["R"]) / 1e5, (p["T"] + p["E"]) / 1e5]})
        st.altair_chart(alt.Chart(buckets).mark_bar(cornerRadiusEnd=3).encode(
            y=alt.Y("Bucket:N", sort=["Fixed", "Variable", "One-time", "Long-term"], title=None), x=alt.X("₹ lakh:Q"),
            color=alt.Color("Bucket:N", scale=alt.Scale(domain=["Fixed", "Variable", "One-time", "Long-term"], range=[NAVY, ORANGE, TEAL, BROWN]), legend=None),
            tooltip=["Bucket", alt.Tooltip("₹ lakh:Q", format=".2f")]).properties(height=170), width="stretch")
        st.subheader("Offer letter for the board")
        if bad:
            st.error("Fix the rules first: the Payroll Head must stop this offer.")
        else:
            letter = [("Basic", p["B"]), ("HRA", p["H"]), ("Special allowance", p["S"]),
                      (f"Employer PF ({'full' if p['pf'] == p['B'] * .12 else 'capped'})", p["pf"]),
                      ("Gratuity (4.81% of Basic)", p["gr"]), ("= Fixed CTC", p["F"]),
                      ("Variable pay (target, next April)", p["V"]),
                      ("Joining bonus" + (f" (clawback {p['C']} months)" if p["C"] else ""), p["J"]),
                      ("Relocation", p["R"]), ("Retention bonus (after 24 months)", p["T"]),
                      ("ESOP grant value", p["E"]), ("= HEADLINE CTC", p["head"])]
            st.dataframe(pd.DataFrame({"Component": [a for a, _ in letter], "Annual ₹": [inr(b) for _, b in letter]}),
                         hide_index=True, width="stretch")
            st.caption("Write this on the board too. Joinees load it from the room, then check each line.")
            if st.button(f"Publish Committee {cno}'s offer to room {room or '…'}", type="primary", disabled=not room, key="pub"):
                rd = room_data(room)
                with BOARD["lock"]:
                    rd["offers"][cno] = {k: p[k] for k in ("B", "H", "pf", "V", "J", "C", "R", "T", "E", "S", "F", "inh")} | {"pf": o["pf"], "time": datetime.now()}
                st.success(f"Published. Joinees can now load Committee {cno}'s offer.")
        st.subheader("One-minute offer call")
        claw = f", repayable in full if you leave within {p['C']} months" if p["C"] else ""
        lines = [f"Committee {cno}: \"Congratulations. Your headline CTC is ₹18 lakh. Here is what that means.",
                 f"Every month: about {inr(p['inh'])} in your bank, after your PF" +
                 (f", professional tax and {inr(p['tf'] / 12)} of income tax." if p["tf"] else
                  " and professional tax; no income tax, because your taxable fixed pay is under ₹12 lakh.")]
        if p["V"]:
            lines.append(f"Next April, if targets are met: variable pay of up to {inr(p['V'])}" +
                         (f", less about {inr(tv)} of tax, because it comes on top of a full year's salary." if tv > 0 else "."))
        if p["J"] or p["R"]:
            parts = []
            if p["J"]:
                parts.append(f"a joining bonus of {inr(p['J'])}{claw}")
            if p["R"]:
                parts.append(f"{inr(p['R'])} towards your move")
            lines.append("One-time: " + ", and ".join(parts) + "." +
                         (f" About {inr(tj)} of the joining bonus goes in tax." if tj > 0 else
                          " The joining bonus adds no tax, because you work only part of that tax year." if p["J"] and start != "Apr" else ""))
        if p["T"] or p["E"]:
            parts = []
            if p["T"]:
                parts.append(f"a retention bonus of {inr(p['T'])} after 24 months")
            if p["E"]:
                parts.append(f"ESOPs worth {inr(p['E'])} today, vesting over 4 years")
            lines.append("Only if you stay: " + " and ".join(parts) + ".")
        lines.append(f"We also put {inr(p['pf'] + p['gr'])} a year into your PF and gratuity: that's savings, not cash.\"")
        st.markdown('<div class="call">' + "<br><br>".join(lines) + "</div>", unsafe_allow_html=True)

# ---------- joinee ----------
PERSONAS = {
    "Kavin, 25 · fresher": ("₹20 lakh education loan; sends ₹10,000 home", 25_900, 25_000, 10_000),
    "Fathima, 28 · ex-HR executive": ("Savings, no loan; values long-term rewards", 0, 20_000, 0),
    "Rohan, 24 · fresher": ("Car EMI; may switch to a startup in a year", 15_000, 20_000, 0),
    "Sowmya, 29 · married": ("Saving for a flat in two years", 0, 15_000, 30_000),
}
with tab_j:
    st.subheader("Live on the offer")
    st.write("Pick your persona, write your dream number, then fill in the offer letter your committee announced, "
             "line by line. You should know exactly what you are signing.")
    persona = st.radio("Persona", list(PERSONAS), horizontal=True, key="j_per")
    story, emi0, rent0, oth0 = PERSONAS[persona]
    st.caption(story + " (edit the monthly amounts below to match your card)")
    left, right = st.columns([1, 1.15], gap="large")
    with left:
        a, b = st.columns(2)
        guess = a.number_input("Step 1 · Your guess: monthly money in the bank (₹)", 0, 10_00_000, 0, 1000, key="j_guess")
        b.selectbox("Your committee", [1, 2, 3, 4, 5], key="j_no")
        st.markdown("**Step 2 · Your offer letter (annual ₹)**")

        def load_offer():
            o = room_data(room)["offers"].get(st.session_state.j_no) if room else None
            if not o:
                st.session_state["load_msg"] = f"Committee {st.session_state.j_no} hasn't published an offer in this room yet."
                return
            for k in ("B", "H", "V", "J", "R", "T", "E"):
                st.session_state["j_" + k] = int(o[k])
            st.session_state.j_pf, st.session_state.j_C, st.session_state.j_S = o["pf"], o["C"], int(round(o["S"]))
            st.session_state["load_msg"] = f"Loaded Committee {st.session_state.j_no}'s offer. Read every line: this is what you're signing."

        st.button("Load my committee's offer from the room", on_click=load_offer, disabled=not room, key="j_load")
        if st.session_state.get("load_msg"):
            st.caption(st.session_state.pop("load_msg"))
        jo, c2 = offer_inputs("j_", SAMPLE)
        bal = build(jo)["S"]
        s_in = c2.number_input("Special allowance", -HEAD, HEAD, 2_91_533, 1, key="j_S")
        q = build(jo, s_in)
        okS = abs(s_in - bal) <= 1000
        checks = [(okS, "Special allowance balances the offer to ₹18 lakh" if okS else
                   f"Special allowance: for ₹18 lakh it should be {inr(bal)}, you entered {inr(s_in)}"),
                  (abs(q["head"] - HEAD) <= 1000, f"Headline CTC adds up to {inr(q['head'])}" +
                   ("" if abs(q["head"] - HEAD) <= 1000 else ": check your lines against the board")),
                  (q["F"] > 0 and q["B"] >= .5 * q["F"] - 1, f"Basic is {q['B'] / q['F']:.0%} of fixed CTC (wage rule: at least 50%)" if q["F"] else "Basic vs fixed CTC"),
                  (True, f"Employer PF {inr(q['pf'])} and gratuity {inr(q['gr'])}: in your CTC, never in your payslip")]
        for ok, t in checks:
            st.markdown(f'<span class="{"ok" if ok else "no"}">{"✓" if ok else "✗"} {t}</span>', unsafe_allow_html=True)
        st.markdown("**Your monthly life**")
        a, b = st.columns(2)
        emi = a.number_input("Monthly EMIs (₹)", 0, 5_00_000, emi0, 100, key=f"j_emi_{persona}")
        rent = b.number_input("Monthly rent (₹)", 0, 5_00_000, rent0, 500, key=f"j_rent_{persona}")
        oth = a.number_input("Other fixed monthly commitments (₹)", 0, 5_00_000, oth0, 500, key=f"j_oth_{persona}")
        payout = b.number_input("Variable pay actually paid (%)", 0, 150, 100, 10, key="j_pay") / 100
        st.markdown("**Step 3 · Life happens**")
        ev_open = room_data(room)["events"] if room else True  # without a room (self-study) the events are always open
        if room:
            @st.fragment(run_every=5)
            def watch_events(seen):
                if room_data(room)["events"] != seen:
                    st.rerun(scope="app")
                st.caption("Life events are open: tick each one as your instructor reads it." if seen else
                           "🔒 Life events unlock in Round 3, when your instructor releases them.")

            watch_events(ev_open)
        ev_bad = st.checkbox("Bad year: variable pay comes in at 60%", key="e_bad", disabled=not ev_open) and ev_open
        ev_mum = st.checkbox("Posting: Mumbai, not Bengaluru. Rent +₹15,000 a month", key="e_mum", disabled=not ev_open) and ev_open
        ev_loan = st.checkbox("Loan reset: education loan rate 9.5% → 10.5%. EMI +₹1,100 a month (Kavin)", key="e_loan", disabled=not ev_open) and ev_open
        ev_sw = st.checkbox("Month-10 call: a startup offers 30% more and you switch. Clawback applies; no retention bonus or ESOPs", key="e_sw", disabled=not ev_open) and ev_open
        if ev_open:
            st.caption("Two more to discuss: the bonus tax cliff shows by itself on this tab, and the juniors will ask, “What was your CTC?”")
    with right:
        if ev_bad:
            payout = min(payout, .6)
        emi_t = emi + (1_100 if ev_loan and persona.startswith("Kavin") else 0)
        rent_t = rent + (15_000 if ev_mum else 0)
        left_m = q["inh"] - emi_t - rent_t - oth
        h12 = q["head"] / 12
        st.subheader(f"Where does {inr(h12)} a month go for {persona.split(',')[0]}?")
        rows = [("Headline ÷ 12", h12, NAVY), ("− One-time and long-term", -(q["J"] + q["R"] + q["T"] + q["E"]) / 12, RED),
                ("− Variable (next April)", -q["V"] / 12, RED), ("= Fixed CTC", q["F"] / 12, NAVY),
                ("− Employer PF + gratuity", -(q["pf"] + q["gr"]) / 12, RED), ("= Fixed cash pay", q["cash"] / 12, NAVY),
                ("− Your PF", -q["pf"] / 12, RED), ("− Professional tax", -PT / 12, RED), ("− Income tax on fixed pay", -q["tf"] / 12, RED),
                ("= MONTHLY IN-HAND", q["inh"], GREEN), ("− EMIs", -emi_t, RED), ("− Rent", -rent_t, RED),
                ("− Other commitments", -oth, RED), ("= Left to spend and save", left_m, GREEN)]
        mx = max(h12, 1)
        html = ""
        for t, v, c in rows:
            if c == RED and abs(v) < 1:
                continue
            w = max(.5, min(100, abs(v) / mx * 100))
            bold = "font-weight:700" if c == GREEN else ""
            html += f'<div class="row" style="{bold}"><span>{t}</span><div><div class="bar" style="width:{w}%;background:{c}"></div></div><span style="text-align:right">{inr(v)}</span></div>'
        st.markdown(html, unsafe_allow_html=True)
        if ev_sw:
            bt = 0
            claw_amt = q["J"] if q["C"] >= 10 else 0
            cash1, bonus_net, lbl = q["inh"] * 10 + q["J"] - claw_amt, None, "10-month cash"
        else:
            vb, tj, tv = bonus_tax(q, payout, start)
            bt = tj + tv
            v_net = q["V"] * payout - tv if april_month(start) >= 6 else 0  # variable pay reaches year one only then
            bonus_net, cash1, lbl = vb - bt, q["inh"] * 12 + q["J"] - tj + v_net, "Year-one cash"
        k1, k2, k3 = st.columns(3)
        k1.metric("Monthly in-hand", inr(q["inh"]))
        k2.metric("Bonuses after tax", "—" if bonus_net is None else inr(bonus_net))
        k3.metric(lbl, inr(cash1), help="All the cash Vettri pays you in this period: salary and bonuses after tax. Relocation is left out because it repays a cost.")
        if guess:
            st.markdown(f"**Your guess: {inr(guess)} a month. Real in-hand: {inr(q['inh'])}. Gap: {inr(guess - q['inh'])} a month.**")
        else:
            st.markdown("**Write your guess in Step 1 to see the gap.**")
        if not ev_sw and bt > 0:
            st.info("Bonus tax: " + " ".join(
                ([f"the joining bonus ({start}) costs {inr(tj)} in tax."] if tj > 0 else [f"the joining bonus ({start}) adds no tax."] if q["J"] else [])
                + ([f"April's variable pay of {inr(q['V'] * payout)} costs {inr(tv)}, because it lands on top of a full year's salary."] if tv > 0 else [])))
        if ev_sw:
            st.warning(f"You leave at month 10: {'the joining bonus of ' + inr(q['J']) + ' must be repaid. ' if q['C'] >= 10 and q['J'] else ''}"
                       "No variable pay, no retention bonus, no ESOPs.")
        st.caption("Monthly in-hand assumes a full tax year of salary. If you join mid-year and your fixed pay is taxable, less tax is deducted until March.")
        if ev_loan and not persona.startswith("Kavin"):
            st.caption("Loan reset affects only Kavin.")
        if left_m < 0:
            st.error("You are short every month: what will you cut, borrow or change?")


# ---------- budget ----------
LINES = [  # (item, type, dream default, real default); fixed commitments are passed in
    ("Rent", "Need", None, None), ("EMIs", "Need", None, None), ("Other fixed commitments", "Need", None, None),
    ("Food and groceries", "Need", 15_000, 10_000), ("Transport", "Need", 6_000, 4_000),
    ("Phone and internet", "Need", 2_000, 1_200), ("Insurance (health, term)", "Need", 2_000, 1_500),
    ("Eating out and shopping", "Want", 18_000, 6_000), ("Travel and weekends", "Want", 15_000, 4_000),
    ("Subscriptions and gadgets", "Want", 5_000, 1_500),
    ("Emergency fund", "Save", 10_000, 5_000), ("SIP / investments", "Save", 15_000, 5_000)]


def health_score(savings_rate, expense_ratio, needs_pct, wants_pct):
    """0-100: savings (40) + expense ratio (30) + 50/30/20 (30)."""
    score = min(max(savings_rate, 0) / 20 * 40, 40)
    score += 30 if expense_ratio <= 70 else 15 if expense_ratio <= 85 else 5
    score += 10 * ((needs_pct <= 50) + (wants_pct <= 30) + (savings_rate >= 20))
    return min(round(score), 100)


def alignment_score(take_home, essentials):
    """0-100: how comfortably the monthly in-hand carries the essentials."""
    if take_home <= 0:
        return 0
    x = essentials / take_home
    return 100 if x <= .5 else 80 if x <= .7 else 50 if x <= .9 else 20


def health_ui(key, income, needs, wants, period="month", align=True):
    """Budget health check: summary, expense ratio, savings goal, 50/30/20, scores and insights. Returns the figures."""
    spend = needs + wants
    savings = income - spend
    goal = st.number_input(f"Savings goal (₹ a {period})", 0, 10**8, 0, 500 if period == "month" else 5000, key=key + "_goal")
    res = dict(income=income, spend=spend, savings=savings, goal=goal, ratio=0, savings_rate=0, needs_pct=0, wants_pct=0, health=None, align=None)
    if income <= 0 or spend <= 0:
        st.info("Enter your income and expenses to see your budget health.")
        return res
    ratio, sr, n_pct, w_pct = (x / income * 100 for x in (spend, savings, needs, wants))
    res.update(ratio=ratio, savings_rate=sr, needs_pct=n_pct, wants_pct=w_pct, health=health_score(sr, ratio, n_pct, w_pct),
               align=alignment_score(income, needs) if align else None)
    k = st.columns(5 if align else 4)
    k[0].metric("Income", inr(income))
    k[1].metric("Expenses", inr(spend))
    k[2].metric("Left to save", inr(savings))
    k[3].metric("Financial health score", f"{res['health']} / 100", help="Savings 40 points, expense ratio 30, 50/30/20 rule 30.")
    if align:
        k[4].metric("CTC–budget alignment", f"{res['align']} / 100", help="80–100: comfortable. 50–79: tight but manageable. Below 50: structurally stressful.")
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("**Expense-to-income ratio**")
        st.progress(min(ratio / 100, 1.0))
        if ratio <= 70:
            st.success(f"Spending {ratio:.1f}% of income: healthy")
        elif ratio <= 85:
            st.warning(f"Spending {ratio:.1f}% of income: monitor closely")
        else:
            st.error(f"Spending {ratio:.1f}% of income: high risk")
    with b:
        st.markdown("**Savings goal tracker**")
        if goal:
            pr = max(0.0, min(savings / goal, 1.0))
            st.progress(pr)
            if pr >= 1:
                st.success("Savings goal achieved!")
            elif pr >= .5:
                st.warning(f"{pr:.0%} of the way: {inr(goal - savings)} more to find")
            else:
                st.error(f"Behind target: {inr(goal - savings)} more to find")
        else:
            st.info("Set a savings goal to track your progress.")
    st.markdown("**50/30/20 check:** " + " · ".join(
        f'<span class="{"ok" if ok else "no"}">{"✓" if ok else "✗"} {t}</span>' for ok, t in
        [(n_pct <= 50, f"Needs {n_pct:.1f}% (up to 50%)"), (w_pct <= 30, f"Wants {w_pct:.1f}% (up to 30%)"), (sr >= 20, f"Savings {sr:.1f}% (at least 20%)")]),
        unsafe_allow_html=True)
    tips = []
    if savings < 0:
        tips.append("You spend more than you earn: the gap has to come from savings or borrowing.")
    if ratio > 85:
        tips.append("A high expense-to-income ratio leaves little room for a shock.")
    if sr < 20:
        tips.append("Savings are below the recommended 20%.")
    if w_pct > 30:
        tips.append("Lifestyle spending is above the 30% guideline.")
    if n_pct > 50:
        tips.append("Essentials take more than half your income: look at rent and EMIs first.")
    st.markdown("**Smart budget insights**\n" + "\n".join("- " + t for t in tips or ["Your budget is balanced and in line with the benchmarks."]))
    return res


def health_sheet(h, period="month"):
    """The health check as a table for the Excel downloads."""
    v = lambda x: "–" if x is None else x
    return pd.DataFrame([(f"Income (₹ a {period})", round(h["income"])), (f"Expenses (₹ a {period})", round(h["spend"])), (f"Left to save (₹ a {period})", round(h["savings"])),
                         (f"Savings goal (₹ a {period})", h["goal"]), ("Expense-to-income ratio (%)", round(h["ratio"], 1)),
                         ("Needs (%, guide up to 50)", round(h["needs_pct"], 1)), ("Wants (%, guide up to 30)", round(h["wants_pct"], 1)),
                         ("Savings (%, guide at least 20)", round(h["savings_rate"], 1)), ("Financial health score (0–100)", v(h["health"])),
                         ("CTC–budget alignment score (0–100)", v(h["align"]))], columns=["Measure", "Value"])


def budget_ui(key, dream_inc, real_inc, fixed, dream_label, real_label):
    """Dream vs real monthly budget. Returns the edited table and the real-budget stats."""
    a, b = st.columns(2)
    a.metric(dream_label, inr(dream_inc))
    b.metric(real_label, inr(real_inc), delta=("-" if real_inc < dream_inc else "+") + "₹" + format_inr(abs(round(real_inc - dream_inc))) + " vs plan", delta_color="normal")
    df0 = pd.DataFrame([{"Item": i, "Type": t, "Dream ₹": fixed.get(i, d), "Real ₹": fixed.get(i, r)} for i, t, d, r in LINES])
    ed = st.data_editor(df0, key=key + "_" + "_".join(str(int(v)) for v in fixed.values()), hide_index=True, width="stretch",
                        num_rows="dynamic", height=36 * (len(df0) + 2),
                        column_config={"Type": st.column_config.SelectboxColumn("Type", options=["Need", "Want", "Save"], required=True),
                                       "Dream ₹": st.column_config.NumberColumn("Dream ₹ a month", min_value=0, step=500),
                                       "Real ₹": st.column_config.NumberColumn("Real ₹ a month", min_value=0, step=500)})
    ed = ed.fillna({"Dream ₹": 0, "Real ₹": 0, "Type": "Want", "Item": "Other"})
    stats = {}
    cd, cr = st.columns(2, gap="large")
    for col, inc, box, title in [("Dream ₹", dream_inc, cd, "Dream budget"), ("Real ₹", real_inc, cr, "Real budget")]:
        tot = ed[col].sum()
        by = ed.groupby("Type")[col].sum().reindex(["Need", "Want", "Save"], fill_value=0)
        gap = inc - tot
        with box:
            st.markdown(f"#### {title}")
            st.metric("Total planned", inr(tot), delta=("Unplanned " + inr(gap)) if gap >= 0 else ("-Short by " + inr(-gap)), delta_color="normal")
            share = by / inc * 100 if inc else by * 0
            st.dataframe(pd.DataFrame({"Bucket": ["Needs", "Wants", "Savings"], "₹ a month": [inr(v) for v in by],
                                       "% of income": [f"{v:.0f}%" for v in share], "50/30/20 guide": ["50%", "30%", "20%"]}),
                         hide_index=True, width="stretch")
            emi_share = (ed.loc[ed["Item"] == "EMIs", col].sum() / inc * 100) if inc else 0
            sav = max(0, inc - by["Need"] - by["Want"])  # what is really left to save
            ef = 6 * by["Need"]
            ef_m = ef / by["Save"] if by["Save"] > 0 else float("inf")
            st.markdown(f"- EMIs take **{emi_share:.0f}%** of income" + (" (above the safe limit of 40%; lenders may allow up to 50%)" if emi_share > 40 else ""))
            st.markdown(f"- Savings rate: **{sav / inc * 100:.0f}%** of income" if inc else "- Savings rate: –")
            st.markdown(f"- Six-month emergency fund: **{inr(ef)}**; at {inr(by['Save'])} saved a month that takes "
                        + (f"**{ef_m:.0f} months**" if by["Save"] > 0 else "**forever** (nothing saved)"))
            if gap < 0:
                st.error(f"{title} doesn't fit: cut {inr(-gap)} a month, or borrow, or change the offer you accept.")
            stats[title] = dict(total=tot, gap=gap, needs=by["Need"], wants=by["Want"], save=by["Save"], emi_share=emi_share,
                                savings_rate=sav / inc * 100 if inc else 0, ef=ef, ef_months=ef_m)
    st.markdown("#### Where the dream meets the payslip")
    long = ed.melt(id_vars=["Item"], value_vars=["Dream ₹", "Real ₹"], var_name="Budget", value_name="₹ a month")
    long["Budget"] = long["Budget"].str.replace(" ₹", "")
    ch = alt.Chart(long).mark_bar(cornerRadiusEnd=3).encode(
        y=alt.Y("Item:N", sort=list(ed["Item"]), title=None), yOffset="Budget:N",
        x=alt.X("₹ a month:Q", title="₹ a month"),
        color=alt.Color("Budget:N", scale=alt.Scale(domain=["Dream", "Real"], range=[ORANGE, NAVY]), legend=alt.Legend(orient="top", title=None)),
        tooltip=["Item", "Budget", alt.Tooltip("₹ a month:Q", format=",")]).properties(height=34 * len(ed))
    st.altair_chart(ch, width="stretch")
    cut = (ed["Dream ₹"] - ed["Real ₹"]).sort_values(ascending=False)
    top = [ed.loc[i, "Item"] for i in cut.index[:3] if cut[i] > 0]
    if top:
        st.info("Biggest cuts from dream to real: " + ", ".join(top) + ". Which cut hurts most, and what would have saved it?")
    st.caption("50/30/20 is a rule of thumb, not a law: with an education loan, needs often run above 50% in year one.")
    st.markdown("#### Budget health check (real budget)")
    real = stats["Real budget"]
    real["health"] = health_ui(key, real_inc, float(real["needs"]), float(real["wants"]))
    return ed, real


with tab_b:
    who = persona.split(",")[0]
    st.subheader(f"Can {who} live on this offer? Dream budget vs real budget")
    st.write("Your **dream budget** is what you planned on the number you guessed. Your **real budget** has to fit "
             "the monthly in-hand from your offer letter. Rent, EMIs and fixed commitments come from the Joinee tab; edit every other line.")
    bud_rp, real_rp = budget_ui(f"bud_{persona}", guess if guess else h12, q["inh"],
                                {"Rent": rent_t, "EMIs": emi_t, "Other fixed commitments": oth},
                                "Dream income (your guess)" if guess else "Dream income (headline ÷ 12)", "Real income (monthly in-hand)")

    # ----- year-one cash calendar -----
    st.markdown("#### Year one, month by month: when does the money actually arrive?")
    st.caption(f"Joining month: {start} (change it in the sidebar)")
    s0 = MONTHS.index(start)
    _, tj_y, tv_y = bonus_tax(q, 0 if ev_sw else payout, start)
    living = float(bud_rp.loc[~bud_rp["Item"].isin(["Rent", "EMIs", "Other fixed commitments"]) & (bud_rp["Type"] != "Save"), "Real ₹"].sum())
    saving = float(bud_rp.loc[bud_rp["Type"] == "Save", "Real ₹"].sum())
    emi_start = 7 if persona.startswith("Kavin") else 1
    cal, bal_run = [], 0.0
    for m in range(1, 13):
        mon = MONTHS[(s0 + m - 1) % 12]
        works = not (ev_sw and m > 10)
        sal = q["inh"] if works else 0
        jb = q["J"] - tj_y if m == 1 else 0
        reloc = q["R"] if m == 1 else 0
        var = q["V"] * payout - tv_y if (mon == "Apr" and m >= 6 and not (ev_sw and m >= 10)) else 0
        claw = -q["J"] if (ev_sw and m == 10 and q["C"] >= 10) else 0
        emi_m = emi_t if m >= emi_start else 0
        out = rent_t + oth + emi_m + living + (q["R"] if m == 1 else 0) + saving
        net = sal + jb + reloc + var + claw - out
        bal_run += net
        cal.append({"Month": f"{m:02d} {mon}", "Salary": round(sal), "Bonuses (after tax)": round(jb + var), "Relocation": round(reloc),
                    "Clawback": round(claw), "Rent + EMI + fixed": round(rent_t + oth + emi_m), "Living costs": round(living + (q["R"] if m == 1 else 0)),
                    "Savings plan": round(saving), "Net this month": round(net), "Running balance": round(bal_run)})
    cal_df = pd.DataFrame(cal)
    base = alt.Chart(cal_df).encode(x=alt.X("Month:N", sort=None, title=None))
    bars = base.mark_bar(cornerRadiusEnd=3).encode(
        y=alt.Y("Net this month:Q", title="₹"), color=alt.condition("datum['Net this month'] >= 0", alt.value(GREEN), alt.value(RED)),
        tooltip=list(cal_df.columns))
    line = base.mark_line(point=True, color=NAVY, strokeWidth=2).encode(y="Running balance:Q")
    st.altair_chart((bars + line).properties(height=300), width="stretch")
    st.caption("Bars: what's left each month after rent, EMIs, living costs and your savings plan. Line: running balance. "
               + ("Kavin's EMI starts in month 7. " if persona.startswith("Kavin") else "")
               + "Variable pay arrives only in April; the joining bonus comes in month 1, each after the extra tax it triggers in its own tax year. Relocation reimburses a cost you pay.")
    worst = cal_df.loc[cal_df["Running balance"].idxmin()]
    if worst["Running balance"] < 0:
        st.error(f"Cash runs out in {worst['Month'][3:]} (month {int(worst['Month'][:2])}): the running balance falls to {inr(worst['Running balance'])}. What will you change?")
    else:
        st.success(f"You end year one with {inr(bal_run)} in the bank, on top of your savings plan of {inr(saving * 12)}.")
        if real_rp["gap"] < 0:
            st.warning("Careful: your monthly budget is short, but one-time money hides it in year one"
                       + (" (the joining bonus, April's variable pay and the EMI holiday)" if persona.startswith("Kavin") else " (the joining bonus and April's variable pay)")
                       + ". Year two has no joining bonus.")
    with st.expander("See the month-by-month table"):
        st.dataframe(cal_df, hide_index=True, width="stretch")

# ---------- score ----------
QUESTIONS = ["Can I pay my EMI and rent every month from the in-hand alone?",
             "How much is left to save each month after fixed commitments?",
             "If the bonus doesn't come, can I still manage?",
             "Could I leave in year one without a big repayment (clawback)?"]
with tab_s:
    st.subheader("Which offer would you actually sign?")
    st.write("Score each committee's final offer from your persona's point of view: 1 = poor, 5 = great. "
             "Then add your group's totals to the board. The highest class total wins.")
    cols = [f"Committee {i}" for i in range(1, 6)]
    if "scores" not in st.session_state:
        st.session_state.scores = pd.DataFrame(0, index=QUESTIONS, columns=cols)
    cfg = {c: st.column_config.NumberColumn(c, min_value=0, max_value=5, step=1) for c in cols}
    edited = st.data_editor(st.session_state.scores, column_config=cfg, width="stretch", key="score_ed")
    totals = edited.sum()
    tc = st.columns(5)
    best = totals.max()
    for c, (name, v) in zip(tc, totals.items()):
        c.metric(name + (" · leading" if best > 0 and v == best else ""), f"{int(v)} / 20")
    st.caption("The best offer isn't the biggest CTC. It's the one you can live on.")
    if st.button(f"Submit our scores to room {room or '…'}", type="primary", disabled=not (room and group), key="sub_scores",
                 help="Enter the room code and your group name in the sidebar first."):
        rd = room_data(room)
        with BOARD["lock"]:
            rd["scores"][group] = {c: int(v) for c, v in totals.items()}
        st.success("Scores submitted to the class leaderboard.")
    if room:
        st.markdown("#### Class leaderboard")
        if st.button("Refresh leaderboard", key="lb_ref"):
            pass
        sc = room_data(room)["scores"]
        if sc:
            tot = pd.DataFrame(sc).T.sum().sort_values(ascending=False)
            st.dataframe(pd.DataFrame({"Committee": tot.index, "Class total": tot.values.astype(int), "Groups scoring": len(sc)}),
                         hide_index=True, width="stretch")
        else:
            st.caption("No scores submitted in this room yet.")

# ---------- reflect and submit ----------
REFLECT = ["What was your guess, what was your real monthly in-hand, and what explains most of the gap?",
           "Which line of the offer letter surprised you most, and why?",
           "Which life event hurt your persona most? What in the offer, or in the budget, would have protected them?",
           "Which committee's offer would you sign, and what trade-off did you accept?",
           "As a future HR manager, what will you say on an offer call so that no joinee feels cheated in month one?",
           "Write one money rule you will follow in your first year at work."]


def to_xlsx(sheets):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name[:31], index=False)
            ws = xw.sheets[name[:31]]
            for c in ws[1]:
                c.font = __import__("openpyxl").styles.Font(bold=True, color="FFFFFF")
                c.fill = __import__("openpyxl").styles.PatternFill("solid", fgColor=NAVY[1:])
            for col in ws.columns:
                w = max(len(str(x.value or "")) for x in col)
                ws.column_dimensions[col[0].column_letter].width = min(70, max(12, w + 2))
                for x in col:
                    x.alignment = __import__("openpyxl").styles.Alignment(wrap_text=True, vertical="top")
    return buf.getvalue()


done = sum(len(str(st.session_state.get(f"r_{n}", "")).strip().split()) >= 15 for n in range(1, len(REFLECT) + 1))

# ---------- my budget today (Smart Budget tracker) ----------
MY_LINES = [("Housing (rent / EMI)", "Need"), ("Food", "Need"), ("Transport", "Need"), ("Utilities", "Need"),
            ("Lifestyle and entertainment", "Want"), ("Others", "Want")]
MY_REFLECT = ["What surprised you most about your spending?", "Name one expense you would reduce next month.",
              "What does the 50/30/20 rule show about your budget?", "Which one financial habit do you want to change?",
              "Your one-line insight from this exercise"]
with tab_p:
    st.subheader("My budget today: your own money, right now")
    st.write("No offer letter needed. Enter what you receive and spend now, whether it's a salary, a stipend or money from home. "
             "Nothing is stored: download your sheet before you close the page.")
    conf0 = st.slider("Before you start: how confident are you about managing your money?", 0, 10, 5, key="p_conf0")
    period = st.radio("Budget period", ["Monthly", "Yearly"], horizontal=True, key="p_period")
    per = "month" if period == "Monthly" else "year"
    p_inc = st.number_input(f"{period} income in hand (₹)", 0, 10**8, 0, 1000, key="p_inc")
    pc = st.columns(3)
    p_exp = {n: pc[i % 3].number_input(f"{n} (₹ a {per})", 0, 10**8, 0, 500, key=f"p_x{i}") for i, (n, _) in enumerate(MY_LINES)}
    st.markdown("#### Budget health check")
    p_h = health_ui("p", p_inc, sum(p_exp[n] for n, t in MY_LINES if t == "Need"), sum(p_exp[n] for n, t in MY_LINES if t == "Want"), per, align=False)
    st.markdown("#### Reflect and download")
    p_ans = [st.text_area(f"{n}. {qq}", key=f"p_r{n}", height=80) for n, qq in enumerate(MY_REFLECT, 1)]
    conf1 = st.slider("And now: how confident are you about managing your money?", 0, 10, 5, key="p_conf1")
    a, b = st.columns(2)
    p_name = a.text_input("Your name", key="p_name").strip()
    p_course = b.text_input("Course / section", key="p_course").strip()
    p_tab = pd.DataFrame([(n, t, p_exp[n], round(p_exp[n] / p_inc * 100, 1) if p_inc else 0) for n, t in MY_LINES],
                         columns=["Category", "Type", f"₹ a {per}", "% of income"])
    p_refl = pd.DataFrame([("Credit", CREDIT), ("Date", date.today().strftime("%d %b %Y")), ("Name", p_name), ("Course / section", p_course),
                           ("Confidence before (0–10)", conf0), ("Confidence after (0–10)", conf1)] + list(zip(MY_REFLECT, p_ans)), columns=["Item", "Response"])
    p_ready = bool(p_name) and p_h["health"] is not None
    st.download_button("Download my budget sheet (.xlsx)",
                       to_xlsx({"Budget health": health_sheet(p_h, per).iloc[:-1], "Expenses": p_tab, "Reflection": p_refl}),
                       file_name=f"{(p_name or 'My').replace(' ', '_')}_Budget.xlsx", type="primary", disabled=not p_ready, key="p_dl",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    if not p_ready:
        st.caption("Enter your name, income and expenses to unlock the download.")

# ---------- my first salary ----------
with tab_m:
    st.subheader("My first salary: plan your real offer")
    st.write("Use this after you get your real offer letter. Type in your own numbers (any CTC), see your monthly take-home, "
             "and plan your first-year budget. Nothing is stored: download your plan before you close the page.")
    st.caption("Uses the new tax regime (FY 2026-27) and a simplified payslip. Check the final numbers against your actual payslip.")
    a, b = st.columns(2)
    with a:
        st.markdown("**Fixed pay (annual ₹)**")
        mB = st.number_input("Basic", 0, 10**8, 0, 10_000, key="m_B")
        mH = st.number_input("HRA", 0, 10**8, 0, 10_000, key="m_H")
        mS = st.number_input("Special allowance and other fixed allowances", 0, 10**8, 0, 10_000, key="m_S")
        mPF = st.selectbox("Your PF deduction", ["12% of Basic", "Capped at ₹3,000 a month", "No PF"], key="m_PF")
        mPT = st.number_input("Professional tax a year (₹; varies by state, 0 in some)", 0, 10_000, 2_500, 100, key="m_PT")
        mOth = st.number_input("Other monthly payroll deductions (canteen, insurance top-up) ₹", 0, 10**6, 0, 100, key="m_od")
    with b:
        st.markdown("**Not paid every month (annual ₹)**")
        mV = st.number_input("Variable pay / performance bonus (target)", 0, 10**8, 0, 10_000, key="m_V")
        mJ = st.number_input("Joining bonus", 0, 10**8, 0, 10_000, key="m_J")
        mStart = st.selectbox("Month I join", MONTHS, index=6, key="m_start")
        mL = st.number_input("Long-term pay (retention bonus, ESOP/RSU value)", 0, 10**8, 0, 10_000, key="m_L")
        mEmp = st.number_input("Employer PF + gratuity + other benefits in CTC", 0, 10**8, 0, 10_000, key="m_E")
        st.markdown("**My monthly life (₹)**")
        mRent = st.number_input("Rent", 0, 10**7, 0, 500, key="m_rent")
        mEmi = st.number_input("EMIs (education loan, vehicle, phone)", 0, 10**7, 0, 500, key="m_emi")
        mFix = st.number_input("Money sent home and other fixed commitments", 0, 10**7, 0, 500, key="m_fix")
    my_cash = mB + mH + mS
    my_pf = {"12% of Basic": mB * .12, "Capped at ₹3,000 a month": min(PF_CAP, mB * .12), "No PF": 0}[mPF]
    my_tax = income_tax(my_cash)
    my_inh = (my_cash - my_pf - mPT - my_tax) / 12 - mOth
    my_ctc = my_cash + mV + mJ + mL + mEmp
    vbx = mV + mJ
    my_bt = sum(split_bonus_tax(my_cash, mJ, mV, mStart))
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Your CTC", inr(my_ctc))
    k2.metric("Income tax on fixed pay (year)", inr(my_tax))
    k3.metric("Monthly in-hand", inr(my_inh))
    k4.metric("Tax when bonuses arrive", inr(my_bt))
    if my_cash and mB < .5 * (my_cash + mEmp):
        st.warning("Your Basic looks below half of your pay. Under the labour codes, wages (Basic + DA) should be at least 50%; ask HR how your structure complies.")
    if my_cash:
        st.markdown("#### My first-year budget")
        bud_my, real_my = budget_ui("bud_my", my_ctc / 12, my_inh, {"Rent": mRent, "EMIs": mEmi, "Other fixed commitments": mFix},
                                    "What the CTC sounds like (CTC ÷ 12)", "My real monthly in-hand")
        plan = pd.DataFrame([("Credit", CREDIT), ("Date", date.today().strftime("%d %b %Y")), ("CTC", my_ctc), ("Fixed cash salary", my_cash),
                             ("Your PF (year)", round(my_pf)), ("Professional tax (year)", mPT), ("Income tax on fixed pay (year)", round(my_tax)),
                             ("Monthly in-hand", round(my_inh)), ("Joining bonus + next April's variable pay", vbx), ("Extra tax when bonuses arrive", round(my_bt)),
                             ("Real budget gap (₹ a month)", round(real_my["gap"])), ("Savings rate (%)", round(real_my["savings_rate"])),
                             ("Six-month emergency fund (₹)", round(real_my["ef"]))], columns=["Item", "Value"])
        st.download_button("Download my salary plan (.xlsx)", to_xlsx({"My salary": plan, "My budget": bud_my, "Budget health": health_sheet(real_my["health"])}),
                           file_name="My_first_salary_plan.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        real_my = None
        st.info("Enter your Basic, HRA and allowances to see your take-home and plan your budget.")

# ---------- terms ----------
with tab_t:
    st.subheader("Terms used in this role play")
    terms = [("Headline CTC", "Everything the firm counts as cost for one year: fixed + variable + one-time + long-term pay."),
             ("Fixed CTC", "Basic + HRA + special allowance + employer PF + gratuity."),
             ("Fixed cash salary", "Basic + HRA + special allowance: the fixed pay that reaches the payslip."),
             ("Variable pay", "Performance bonus, paid once a year (next April) only if targets are met."),
             ("One-time pay", "Joining bonus and relocation. The bonus may carry a clawback."),
             ("Long-term pay", "Retention bonus (after 24 months) or ESOPs (vest over years): cash only later, if you stay."),
             ("Monthly in-hand", "(Fixed cash salary − your PF − professional tax − income tax) ÷ 12."),
             ("Spendable income", "Monthly in-hand − EMIs, rent and other fixed commitments."),
             ("The ₹12 lakh line", "New regime, FY 2026-27: no tax if taxable income is ₹12 lakh or less. Cross it and tax applies to the whole income, "
                                   "with marginal relief just above ₹12 lakh. Standard deduction ₹75,000; 4% cess. "
                                   "Each bonus counts in the tax year (April to March) in which it is paid."),
             ("PF cap", "PF is 12% of Basic. An employer may limit it to the ₹25,000 monthly wage ceiling (since 17 September 2026): ₹3,000 a month from each side."),
             ("EMI limit", "Keep all EMIs within 40% of take-home. A lender may allow up to 50%, but that is their limit, not a safe target."),
             ("Emergency fund", "3–6 months of essentials (needs, including rent and EMIs), easy to withdraw. This app plans for 6."),
             ("Expense-to-income ratio", "Needs + wants ÷ income. Up to 70% healthy, 70–85% watch, above 85% high risk."),
             ("Financial health score", "Out of 100: savings (40), expense ratio (30) and the 50/30/20 rule (30)."),
             ("CTC–budget alignment", "How easily your monthly in-hand carries your needs: 100 if they take up to 50% of it, 80 up to 70%, 50 up to 90%, otherwise 20."),
             ("Wage rule", "Labour codes: Basic (with DA) at least 50% of pay. Here: Basic at least 50% of fixed CTC.")]
    st.dataframe(pd.DataFrame(terms, columns=["Term", "Definition"]), hide_index=True, width="stretch")
    st.caption("Simplified for class: professional tax ₹2,500 a year; gratuity 4.81% of Basic; no other deductions or exemptions.")

# ---------- stickers, XP and credit ----------
STICKERS = [  # (id, emoji, name, how to earn, earned?)
    ("rules", "🧮", "Rule Keeper", "Design an offer that passes every rule", not bad),
    ("detective", "🔍", "Payslip Detective", "Copy an offer letter that adds up to ₹18 lakh", okS and abs(q["head"] - HEAD) <= 1000),
    ("reality", "🎯", "Reality Check", "Write your guess and face the gap", bool(guess)),
    ("cliff", "🧗", "Cliff Spotter", "See a bonus push a tax year past ₹12 lakh", (not ev_sw) and bt > 0),
    ("storm", "⛈️", "Storm Survivor", "Survive 2+ life events without going short", (ev_bad + ev_mum + ev_loan + ev_sw) >= 2 and left_m >= 0),
    ("balance", "⚖️", "Budget Balancer", "Make the real budget fit the in-hand", real_rp["gap"] >= 0),
    ("safety", "🛟", "Safety Net", "Build a 6-month emergency fund within 12 months", real_rp["ef_months"] <= 12),
    ("judge", "🗳️", "Fair Judge", "Score at least 2 offers on every question", int((edited > 0).all().sum()) >= 2),
    ("reflect", "📝", "Deep Thinker", "Answer all six reflection questions", done == len(REFLECT)),
    ("dayone", "💼", "Day One Ready", "Plan your own first salary with a budget that fits", real_my is not None and real_my["gap"] >= 0),
]
earned = [x for x in STICKERS if x[4]]
xp = 100 * len(earned)
LEVELS = [(0, "Campus Rookie"), (300, "Payslip Reader"), (600, "Budget Boss"), (900, "CFO of My Life")]
level = [n for t, n in LEVELS if xp >= t][-1]
nxt = next((t for t, _ in LEVELS if t > xp), None)
if room and group:
    with BOARD["lock"]:
        room_data(room)["xp"][group] = xp
prev = set(st.session_state.get("earned_ids", []))
for sid, emo, name, how, _ in earned:
    if sid not in prev and st.session_state.get("seen_once"):
        st.toast(f"{emo} Sticker unlocked: {name}!")
if st.session_state.get("seen_once") and level != st.session_state.get("level") and xp > st.session_state.get("xp", 0):
    st.balloons()
st.session_state.update(earned_ids=[x[0] for x in earned], earned_names=[x[2] for x in earned], xp=xp, level=level, seen_once=True)

with tab_r:
    st.subheader("Reflect, then download your workbook")
    st.write("Answer the questions in your own words, then download the Excel workbook and submit it as your instructor asks.")
    a, b = st.columns(2)
    a.text_input("Group name or number (set in the sidebar)", value=group, disabled=True, key="r_group_show")
    members = b.text_input("Members (roll numbers)", key="r_members")
    role = st.selectbox("Your side in the role play", ["Joinee", "Committee"], key="r_role")
    answers = [st.text_area(f"{n}. {qq}", key=f"r_{n}", height=90) for n, qq in enumerate(REFLECT, 1)]
    done = sum(len(x.strip().split()) >= 15 for x in answers)
    st.progress(done / len(REFLECT), text=f"{done} of {len(REFLECT)} answers have at least 15 words")
    letter_j = pd.DataFrame([("Basic", q["B"]), ("HRA", q["H"]), ("Special allowance", q["S"]), ("Employer PF", q["pf"]),
                             ("Gratuity", q["gr"]), ("Fixed CTC", q["F"]), ("Variable pay (target)", q["V"]),
                             ("Joining bonus", q["J"]), ("Clawback (months)", q["C"]), ("Relocation", q["R"]),
                             ("Retention bonus", q["T"]), ("ESOP grant value", q["E"]), ("Headline CTC", q["head"])],
                            columns=["Component", "Annual ₹"])
    ladder = pd.DataFrame([(t, round(v)) for t, v, _ in rows], columns=["Step", "₹ a month"])
    events = pd.DataFrame([("Bad year (variable at 60%)", ev_bad), ("Mumbai posting", ev_mum), ("Loan reset", ev_loan),
                           ("Month-10 switch", ev_sw)], columns=["Life event", "Applied"])
    scores = edited.copy()
    scores.loc["TOTAL"] = scores.sum()
    scores = scores.reset_index().rename(columns={"index": "Question"})
    design = pd.DataFrame([(t, v) for t, v in [("Basic", p["B"]), ("HRA", p["H"]), ("Special allowance", p["S"]), ("Employer PF", p["pf"]),
                                               ("Gratuity", p["gr"]), ("Fixed CTC", p["F"]), ("Variable pay", p["V"]), ("Joining bonus", p["J"]),
                                               ("Clawback (months)", p["C"]), ("Relocation", p["R"]), ("Retention bonus", p["T"]),
                                               ("ESOP grant value", p["E"]), ("Monthly in-hand", round(p["inh"])),
                                               ("All rules passed", "Yes" if not bad else "No")]], columns=["Committee design", "Value"])
    summary = pd.DataFrame([("Credit", CREDIT), ("Date", date.today().strftime("%d %b %Y")), ("Group", group), ("Members", members),
                            ("Side", role), ("Persona", persona), ("Committee", st.session_state.get("j_no", 1)),
                            ("Joining month", start), ("Guess (₹ a month)", guess), ("Real monthly in-hand (₹)", round(q["inh"])),
                            ("Gap (₹ a month)", round(guess - q["inh"]) if guess else ""),
                            ("Left to spend and save (₹ a month)", round(left_m)),
                            ("Real budget gap (₹ a month)", round(real_rp["gap"])), ("Savings rate (%)", round(real_rp["savings_rate"])),
                            ("Stickers earned", ", ".join(st.session_state.get("earned_names", []))),
                            ("XP", st.session_state.get("xp", 0))], columns=["Item", "Value"])
    refl = pd.DataFrame({"Question": REFLECT, "Answer": answers})
    budget_x = bud_rp.copy()
    xbytes = to_xlsx({"Summary": summary, "Cash calendar": cal_df, "Reflections": refl, "Offer letter (joinee)": letter_j, "Take-home ladder": ladder,
                      "Budget": budget_x, "Budget health": health_sheet(real_rp["health"]), "Life events": events, "Scores": scores, "Committee design": design})
    def mark_submitted():
        if room and group:
            rd = room_data(room)
            with BOARD["lock"]:
                rd["subs"][group] = datetime.now().strftime("%H:%M")
                rd["xp"][group] = st.session_state.get("xp", 0)

    fname = f"DayOneOffer_{(group or 'group').replace(' ', '_')}.xlsx"
    st.download_button("Download my role play workbook (.xlsx)", xbytes, file_name=fname, type="primary",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", disabled=done < len(REFLECT), on_click=mark_submitted,
                       help="Answer all six questions (15+ words each) to unlock the download.")
    if done < len(REFLECT):
        st.caption("The download unlocks when all six answers have at least 15 words.")


with st.sidebar:
    st.markdown(f'<div class="lvl">Level<b>{level}</b>{xp} XP' + (f" · {nxt - xp} XP to the next level" if nxt else " · top level!") + "</div>",
                unsafe_allow_html=True)
    st.progress(min(1.0, xp / 1000))
    st.markdown("**Sticker book**")
    cells = "".join(f'<div class="{"" if e else "lock"}" title="{how}"><span style="font-size:34px">{emo}</span><br>{name}</div>'
                    for _, emo, name, how, e in STICKERS)
    st.markdown(f'<div class="stk">{cells}</div>', unsafe_allow_html=True)
    with st.expander("How to earn stickers"):
        for _, emo, name, how, e in STICKERS:
            st.markdown(f"{'✅' if e else '⬜'} {emo} **{name}**: {how}")
    st.caption(CREDIT)

with tab_i:
    st.subheader("Instructor view")
    try:
        PW = st.secrets.get("INSTRUCTOR_PASSWORD", "")
    except Exception:
        PW = ""
    if not PW:
        st.info("Set INSTRUCTOR_PASSWORD in your app's Secrets (Streamlit Cloud → app settings → Secrets) to turn this view on.")
    elif st.text_input("Password", type="password", key="i_pw") != PW:
        st.caption("Enter the instructor password.")
    else:
        rooms = sorted(BOARD["rooms"])
        if not rooms:
            st.caption("No rooms yet. Rooms appear when students enter a room code.")
        else:
            ir = st.selectbox("Room", rooms, index=rooms.index(room) if room in rooms else 0, key="i_room")

            def release_events():
                with BOARD["lock"]:
                    room_data(ir)["events"] = st.session_state[f"i_ev_{ir}"]

            st.toggle("Release life events", value=room_data(ir)["events"], key=f"i_ev_{ir}", on_change=release_events,
                      help="Switch on at the start of Round 3. The events unlock on every joinee's screen in this room within a few seconds.")
            st.caption(f"Room {ir}: life events are " + ("open to joinees." if room_data(ir)["events"] else "locked until you switch this on."))

            @st.fragment(run_every=10)
            def live_panel():
                rd = room_data(ir)
                st.caption(f"Live · refreshes every 10 seconds · {datetime.now().strftime('%H:%M:%S')}")
                offers = pd.DataFrame([{"Committee": c, "Monthly in-hand": round(o["inh"]), "Fixed CTC": round(o["F"]), "Basic": o["B"],
                                        "Variable": o["V"], "Joining bonus": o["J"], "Clawback (months)": o["C"], "Relocation": o["R"],
                                        "Retention": o["T"], "ESOPs": o["E"], "PF": "Capped" if o["pf"] == "cap" else "Full", "Published": o["time"].strftime("%H:%M")}
                                       for c, o in sorted(rd["offers"].items())])
                k1, k2, k3 = st.columns(3)
                k1.metric("Offers published", len(rd["offers"]))
                k2.metric("Groups scoring", len(rd["scores"]))
                k3.metric("Workbooks downloaded", len(rd["subs"]))
                st.markdown("**Offers**")
                if len(offers):
                    st.dataframe(offers, hide_index=True, width="stretch")
                else:
                    st.caption("None yet.")
                sc = pd.DataFrame(rd["scores"]).T if rd["scores"] else pd.DataFrame()
                lb = pd.DataFrame()
                if len(sc):
                    tot = sc.sum().sort_values(ascending=False)
                    lb = pd.DataFrame({"Committee": tot.index, "Class total": tot.values.astype(int)})
                    st.markdown("**Which offer would the class sign?**")
                    st.altair_chart(alt.Chart(lb).mark_bar(cornerRadiusEnd=4, color=ORANGE).encode(
                        x=alt.X("Class total:Q"), y=alt.Y("Committee:N", sort="-x", title=None),
                        tooltip=["Committee", "Class total"]).properties(height=40 * len(lb) + 20), width="stretch")
                xpdf = pd.DataFrame(sorted(rd["xp"].items(), key=lambda x: -x[1]), columns=["Group", "XP"])
                if len(xpdf):
                    xpdf["Downloaded workbook"] = xpdf["Group"].map(rd["subs"]).fillna("–")
                    st.markdown("**Sticker XP by group**")
                    st.dataframe(xpdf, hide_index=True, width="stretch")
                rec = {"Offers": offers if len(offers) else pd.DataFrame({"Note": ["No offers"]}),
                       "Score totals": lb if len(lb) else pd.DataFrame({"Note": ["No scores"]}),
                       "Scores by group": sc.reset_index().rename(columns={"index": "Group"}) if len(sc) else pd.DataFrame({"Note": ["No scores"]}),
                       "XP and submissions": xpdf if len(xpdf) else pd.DataFrame({"Note": ["No groups"]}),
                       "About": pd.DataFrame([("Room", ir), ("Downloaded", datetime.now().strftime("%d %b %Y %H:%M")), ("Credit", CREDIT)], columns=["Item", "Value"])}
                st.download_button("Download class record (.xlsx)", to_xlsx(rec), file_name=f"DayOneOffer_room_{ir}.xlsx",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="i_dl")

            live_panel()
            if st.button(f"Clear room {ir}", key="i_clear", help="Removes this room's offers, scores and XP from memory, and locks the life events again."):
                with BOARD["lock"]:
                    BOARD["rooms"].pop(ir, None)
                st.session_state.pop(f"i_ev_{ir}", None)
                st.rerun()
        st.caption("Data lives only in the app's memory and empties when the app restarts. Download the class record before you leave.")

st.markdown(f'<div class="foot">{CREDIT}<br>For teaching use. Tax and payroll rules are simplified; check your own payslip.</div>', unsafe_allow_html=True)
