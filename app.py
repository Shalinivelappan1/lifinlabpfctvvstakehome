"""Day One Offer: role play lab (Personal Finance, PGP HR).
Committees design an ₹18 lakh CTC offer; joinees copy the offer letter line by line,
see their real monthly take-home, apply life events and score every offer.
Run:  streamlit run app.py
"""
import altair as alt
import pandas as pd
import streamlit as st

HEAD, PT, SD = 18_00_000, 2_500, 75_000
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
</style>""", unsafe_allow_html=True)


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
    pf = min(21_600, o["B"] * .12) if o["pf"] == "cap" else o["B"] * .12
    gr = int(o["B"] * .0481)
    S = special if special is not None else HEAD - (o["B"] + o["H"] + pf + gr + o["V"] + o["J"] + o["R"] + o["T"] + o["E"])
    F = o["B"] + o["H"] + S + pf + gr
    cash = o["B"] + o["H"] + S
    tf = income_tax(cash)
    inh = (cash - pf - PT - tf) / 12
    head = F + o["V"] + o["J"] + o["R"] + o["T"] + o["E"]
    return dict(o, pf=pf, gr=gr, S=S, F=F, cash=cash, tf=tf, inh=inh, head=head)


def bonus_tax(p, payout):
    vb = p["V"] * payout + p["J"]
    return vb, income_tax(p["cash"] + vb) - p["tf"]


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
    o["pf"] = c1.selectbox("Employer PF", ["full", "cap"], format_func=lambda x: "12% of Basic (full)" if x == "full" else "Capped at ₹1,800 a month", key=prefix + "pf")
    o["V"] = c2.number_input("Variable pay (target, paid next April)", 0, HEAD, defaults["V"], 5000, key=prefix + "V")
    o["J"] = c1.number_input("Joining bonus", 0, HEAD, defaults["J"], 5000, key=prefix + "J")
    o["C"] = c2.selectbox("Clawback if the joinee leaves within", [0, 6, 12], index=2, format_func=lambda m: "No clawback" if m == 0 else f"{m} months", key=prefix + "C")
    o["R"] = c1.number_input("Relocation", 0, HEAD, defaults["R"], 5000, key=prefix + "R")
    o["T"] = c2.number_input("Retention bonus (after 24 months)", 0, HEAD, defaults["T"], 5000, key=prefix + "T")
    o["E"] = c1.number_input("ESOP grant value (4-year vesting)", 0, HEAD, defaults["E"], 5000, key=prefix + "E")
    return o, c2


SAMPLE = dict(B=6_75_000, H=2_70_000, V=1_50_000, J=1_50_000, R=50_000, T=1_00_000, E=0)

# ---------- header ----------
st.title("Day One Offer · role play lab")
st.write("Vettri Consumer Tech is hiring 12 HR Management Trainees with an ₹18 lakh headline CTC. "
         "Committees design the offer. Joinees find out what it puts in the bank, and decide which offer wins.")
st.markdown('<div class="strip">Comp and Ben asks what the offer costs. Personal Finance asks what it pays.</div>', unsafe_allow_html=True)

tab_c, tab_j, tab_b, tab_s, tab_t = st.tabs(["Committee: design", "Joinee: live on it", "Budget", "Score the offers", "Terms"])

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
        vb, bt = bonus_tax(p, 1)
        k1, k2, k3 = st.columns(3)
        k1.metric("Monthly in-hand", inr(p["inh"]))
        k2.metric("Tax on fixed pay (year)", inr(p["tf"]))
        k3.metric("Extra tax when bonuses arrive", inr(bt))
        buckets = pd.DataFrame({"Bucket": ["Fixed", "Variable", "One-time", "Long-term"],
                                "₹ lakh": [p["F"] / 1e5, p["V"] / 1e5, (p["J"] + p["R"]) / 1e5, (p["T"] + p["E"]) / 1e5]})
        st.bar_chart(buckets, x="Bucket", y="₹ lakh", color=NAVY, horizontal=True, height=200)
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
            st.caption("Write this on the board. Joinees copy each line into their own offer letter.")
        st.subheader("One-minute offer call")
        claw = f", repayable in full if you leave within {p['C']} months" if p["C"] else ""
        lines = [f"Committee {cno}: \"Congratulations. Your headline CTC is ₹18 lakh. Here is what that means.",
                 f"Every month: about {inr(p['inh'])} in your bank, after your PF" +
                 (f", professional tax and {inr(p['tf'] / 12)} of income tax." if p["tf"] else
                  " and professional tax; no income tax, because your taxable fixed pay is under ₹12 lakh.")]
        if p["V"]:
            lines.append(f"Next April, if targets are met: variable pay of up to {inr(p['V'])}.")
        if p["J"] or p["R"]:
            parts = []
            if p["J"]:
                parts.append(f"a joining bonus of {inr(p['J'])}{claw}")
            if p["R"]:
                parts.append(f"{inr(p['R'])} towards your move")
            lines.append("One-time: " + ", and ".join(parts) + "." +
                         (f" When bonuses arrive, your income crosses ₹12 lakh and about {inr(bt)} goes in tax." if bt > 0 else ""))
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
        st.markdown("**Step 2 · Your offer letter (annual ₹, copy from the board)**")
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
        ev_bad = st.checkbox("Bad year: variable pay comes in at 60%", key="e_bad")
        ev_mum = st.checkbox("Posting: Mumbai, not Bengaluru. Rent +₹15,000 a month", key="e_mum")
        ev_loan = st.checkbox("Loan reset: education loan rate 9.5% → 10.5%. EMI +₹1,100 a month (Kavin)", key="e_loan")
        ev_sw = st.checkbox("Month-10 call: you switch jobs. Clawback applies; no retention bonus or ESOPs", key="e_sw")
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
            claw_amt = q["J"] if q["C"] >= 10 else 0
            cash1, bonus_net, lbl = q["inh"] * 10 + q["J"] - claw_amt, None, "Cash from Vettri in 10 months"
        else:
            vb, bt = bonus_tax(q, payout)
            bonus_net, cash1, lbl = vb - bt, q["inh"] * 12 + vb - bt, "Year-one cash from Vettri"
        k1, k2, k3 = st.columns(3)
        k1.metric("Monthly in-hand", inr(q["inh"]))
        k2.metric("Bonuses after the tax they trigger", "—" if bonus_net is None else inr(bonus_net))
        k3.metric(lbl, inr(cash1))
        if guess:
            st.markdown(f"**Your guess: {inr(guess)} a month. Real in-hand: {inr(q['inh'])}. Gap: {inr(guess - q['inh'])} a month.**")
        else:
            st.markdown("**Write your guess in Step 1 to see the gap.**")
        if not ev_sw and bt > 0:
            st.info(f"Bonus tax cliff: {inr(vb)} of bonuses this year push income past ₹12 lakh, and {inr(bt)} goes in tax.")
        if ev_sw:
            st.warning(f"You leave at month 10: {'the joining bonus of ' + inr(q['J']) + ' must be repaid. ' if q['C'] >= 10 and q['J'] else ''}"
                       "No variable pay, no retention bonus, no ESOPs.")
        if ev_loan and not persona.startswith("Kavin"):
            st.caption("Loan reset affects only Kavin.")
        if left_m < 0:
            st.error("You are short every month: what will you cut, borrow or change?")


# ---------- budget ----------
LINES = [  # (item, type, dream default, real default) - fixed commitments filled from the Joinee tab
    ("Rent", "Need", None, None), ("EMIs", "Need", None, None), ("Other fixed commitments", "Need", None, None),
    ("Food and groceries", "Need", 15_000, 10_000), ("Transport", "Need", 6_000, 4_000),
    ("Phone and internet", "Need", 2_000, 1_200), ("Insurance (health, term)", "Need", 2_000, 1_500),
    ("Eating out and shopping", "Want", 18_000, 6_000), ("Travel and weekends", "Want", 15_000, 4_000),
    ("Subscriptions and gadgets", "Want", 5_000, 1_500),
    ("Emergency fund", "Save", 10_000, 5_000), ("SIP / investments", "Save", 15_000, 5_000)]
with tab_b:
    who = persona.split(",")[0]
    st.subheader(f"Can {who} live on this offer? Dream budget vs real budget")
    st.write("Your **dream budget** is what you planned on the number you guessed. Your **real budget** has to fit "
             "the monthly in-hand from your offer letter. Rent, EMIs and fixed commitments come from the Joinee tab; "
             "edit every other line.")
    dream_inc = guess if guess else h12
    real_inc = q["inh"]
    a, b = st.columns(2)
    a.metric("Dream income (your guess)" if guess else "Dream income (headline ÷ 12)", inr(dream_inc))
    b.metric("Real income (monthly in-hand)", inr(real_inc), delta=("-" if real_inc < dream_inc else "+") + "₹" + format_inr(abs(round(real_inc - dream_inc))) + " vs dream", delta_color="normal")
    fixed = {"Rent": rent_t, "EMIs": emi_t, "Other fixed commitments": oth}
    df0 = pd.DataFrame([{"Item": i, "Type": t, "Dream ₹": fixed.get(i, d), "Real ₹": fixed.get(i, r)} for i, t, d, r in LINES])
    bk = f"bud_{persona}_{int(emi_t)}_{int(rent_t)}_{int(oth)}"
    ed = st.data_editor(df0, key=bk, hide_index=True, width="stretch", num_rows="dynamic", height=36 * (len(df0) + 2),
                        column_config={"Type": st.column_config.SelectboxColumn("Type", options=["Need", "Want", "Save"], required=True),
                                       "Dream ₹": st.column_config.NumberColumn("Dream ₹ a month", min_value=0, step=500),
                                       "Real ₹": st.column_config.NumberColumn("Real ₹ a month", min_value=0, step=500)})
    ed = ed.fillna({"Dream ₹": 0, "Real ₹": 0, "Type": "Want"})

    def summary(col, inc):
        tot = ed[col].sum()
        by = ed.groupby("Type")[col].sum().reindex(["Need", "Want", "Save"], fill_value=0)
        return tot, by, inc - tot

    cd, cr = st.columns(2, gap="large")
    for col, inc, box, title in [("Dream ₹", dream_inc, cd, "Dream budget"), ("Real ₹", real_inc, cr, "Real budget")]:
        tot, by, gap = summary(col, inc)
        with box:
            st.markdown(f"#### {title}")
            st.metric("Total planned", inr(tot), delta=("Unplanned " + inr(gap)) if gap >= 0 else ("-Short by " + inr(-gap)),
                      delta_color="normal")
            share = by / inc * 100 if inc else by * 0
            st.dataframe(pd.DataFrame({"Bucket": ["Needs", "Wants", "Savings"], "₹ a month": [inr(v) for v in by],
                                       "% of income": [f"{v:.0f}%" for v in share], "50/30/20 guide": ["50%", "30%", "20%"]}),
                         hide_index=True, width="stretch")
            emi_share = (ed.loc[ed["Item"] == "EMIs", col].sum() / inc * 100) if inc else 0
            sav = by["Save"] + max(gap, 0)
            needs = by["Need"]
            ef = 6 * needs
            st.markdown(f"- EMIs take **{emi_share:.0f}%** of income" + (" (lenders get uneasy above about 40–50%)" if emi_share > 40 else ""))
            st.markdown(f"- Savings rate: **{sav / inc * 100:.0f}%** of income" if inc else "- Savings rate: –")
            st.markdown(f"- Six-month emergency fund: **{inr(ef)}**; at {inr(by['Save'])} saved a month that takes "
                        + (f"**{ef / by['Save']:.0f} months**" if by["Save"] > 0 else "**forever** (nothing saved)"))
            if gap < 0:
                st.error(f"{title} doesn't fit: cut {inr(-gap)} a month, or borrow, or change the offer you accept.")
    st.markdown("#### Where the dream meets the payslip")
    long = ed.melt(id_vars=["Item"], value_vars=["Dream ₹", "Real ₹"], var_name="Budget", value_name="₹ a month")
    long["Budget"] = long["Budget"].str.replace(" ₹", "")
    ch = alt.Chart(long).mark_bar(cornerRadiusEnd=3).encode(
        y=alt.Y("Item:N", sort=list(ed["Item"]), title=None), yOffset="Budget:N",
        x=alt.X("₹ a month:Q", title="₹ a month"),
        color=alt.Color("Budget:N", scale=alt.Scale(domain=["Dream", "Real"], range=[ORANGE, NAVY]), legend=alt.Legend(orient="top", title=None)),
        tooltip=["Item", "Budget", alt.Tooltip("₹ a month:Q", format=",")]).properties(height=34 * len(ed))
    st.altair_chart(ch, width="stretch")
    tot_d, tot_r = ed["Dream ₹"].sum(), ed["Real ₹"].sum()
    cut = (ed["Dream ₹"] - ed["Real ₹"]).sort_values(ascending=False)
    top = [ed.loc[i, "Item"] for i in cut.index[:3] if cut[i] > 0]
    if top:
        st.info("Biggest cuts from dream to real: " + ", ".join(top) +
                ". Debrief: which cut hurts most, and which offer design would have saved it?")
    st.caption("50/30/20 is a rule of thumb, not a law: with an education loan, needs often run above 50% in year one.")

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
                                   "with marginal relief just above ₹12 lakh. Standard deduction ₹75,000; 4% cess."),
             ("Wage rule", "Labour codes: Basic (with DA) at least 50% of pay. Here: Basic at least 50% of fixed CTC.")]
    st.dataframe(pd.DataFrame(terms, columns=["Term", "Definition"]), hide_index=True, width="stretch")
    st.caption("Simplified for class: professional tax ₹2,500 a year; gratuity 4.81% of Basic; no other deductions or exemptions.")
