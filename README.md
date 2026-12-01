# Expert Consensus — Global Expert & Policy Consensus Database

A self-updating static web archive consolidating vetted academic, scientific, and judicial consensus surveys across **5 disciplines** and **22 panels** (`769 surveys · 1,809 questions`):

### 1. Economics (12 Panels)
- **US, Europe, and Finance** — [Kent A. Clark Center Forum (IGM)](https://kentclarkcenter.org/) *(auto-updated monthly)*
- **FT–Booth Policy** — [FT–Booth US Macroeconomists Survey](https://kentclarkcenter.org/surveys/ft-booth-us-macroeconomists-survey/) *(structural policy questions only; calendar forecasts excluded)*
- **AEA Policy Surveys (1990–2021)** — [Geide-Stevenson & La Parra-Pérez (2021)](https://www.aeaweb.org/conference/2022/preliminary/paper/HBhGyFD7) *(46 classic propositions with 1990–2021 trends)*, [Whaples (2009)](https://econjwatch.org/articles/the-policy-views-of-american-economic-association-members-the-results-of-a-new-survey), and [Davis & Figgins (2009)](https://econjwatch.org/articles/do-economists-believe-american-democracy-is-working)
- **US Labor & Public Econ** — [Fuchs, Krueger & Poterba (1998, *JEL* / NBER w6151)](https://www.nber.org/papers/w6151) *(top-40 US department labor & public economists on 0–100 policy & redistribution scales)*
- **Social Discounting Survey** — [Drupp, Freeman, Groom & Nesje (2018, *AEJ: Economic Policy*)](https://www.aeaweb.org/articles?id=10.1257/pol.20150294) *(N=185 intergenerational discounting specialists)*
- **UK** — [CfM–NIESR Survey](https://www.cfmsurvey.org/surveys) *(2014–2026 archive)*
- **Germany** — [ifo–F.A.Z. Ökonomenpanel](https://www.ifo.de/umfrage/oekonomenpanel) *(German university professors; translated into English)*
- **Switzerland** — [KOF–NZZ Economists Survey (ETH Zurich)](https://kof.ethz.ch/en/surveys/experts-surveys/economists-surveys.html)
- **Australia** — [ESA National Economic Panel](https://esacentral.org.au/polls)
- **New Zealand** — [New Zealand Economics Experts Survey (NZEES)](https://www.nzae.org.nz/news/new-zealand-economics-experts-survey/)

### 2. Political Science & International Relations (3 Panels)
- **Foreign Affairs** — [Foreign Affairs *Ask the Experts*](https://www.foreignaffairs.com/browse/ask-the-experts) *(27 debates with 5-point distributions, confidence weights, and 1,100+ named scholar quotes)*
- **Bright Line Watch** — [Bright Line Watch US Political Scientist Surveys](https://brightlinewatch.org/survey-data-and-replication-material/) *(Waves 14, 28, 29, 30: constitutional & electoral reforms, Senate filibuster, SCOTUS term limits, constitutional hardball, executive constraints)*
- **TRIP IR Panel** — [William & Mary Teaching, Research & International Policy (TRIP) Snap Polls](https://trip.wm.edu/research/snap-polls) *(N=726–949 US IR scholars on alliances, proliferation, tariffs, foreign aid, and sanctions ethics)*

### 3. Law & Legal Theory (2 Panels)
- **US Law Professors** — [Martinez & Tobia (2023, *Georgetown Law Journal*)](https://www.law.georgetown.edu/georgetown-law-journal/in-print/volume-112/volume-112-issue-1-october-2023/what-do-law-professors-believe-about-the-law/) *(N=512 US law professors across 83 core constitutional, statutory, criminal, private law, jurisprudence, and AI/corporate personhood propositions)*
- **BLW Legal Panel** — [Bright Line Watch Law Professors & Federal/State Judges Survey](https://brightlinewatch.org/survey-data-and-replication-material/) *(N=292 law school faculty and federal/state judges on originalism, presumption of regularity, nationwide injunctions, and emergency docket)*

### 4. Psychology & Behavioral Science (3 Panels)
- **Eyewitness Psychology** — [Kassin, Tubb, Hosch & Memon (2001, *American Psychologist*)](https://doi.org/10.1037/0003-066X.56.5.405) *(N=64 forensic/memory experts across 30 courtroom eyewitness propositions)*
- **Teen Digital Tech Panel** — [Capraro, Gentzkow, Haidt, Van Bavel et al. (2025 Delphi Review)](https://osf.io/preprints/psyarxiv/b94dy) *(N=108–150 researchers across 26 adolescent smartphone, social media, and policy propositions)*
- **Intelligence Research** — [Rindermann, Becker & Coyle (2016, *Frontiers in Psychology*)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4804158/) *(N=71 cognitive ability researchers)*

### 5. Science & Public Health (2 Panels)
- **AAAS Scientists** — [Pew Research Center & AAAS Survey of U.S. Scientists](https://www.pewresearch.org/science/2015/01/29/public-and-scientists-views-on-science-and-society/) *(N=3,748 AAAS scientists on vaccines, GMOs, climate, nuclear power, fracking, basic research funding, and regulatory science)*
- **Harvard HICRC Firearms** — [Harvard Injury Control Research Center Firearm Researcher Surveys](https://hsph.harvard.edu/research/injury-control/firearm-researcher-surveys/) *(published peer-reviewed firearm researchers)*

Live site: https://jeddyng.github.io/igm-polls-consolidated/

## Features

- **Cascading `Discipline → Panel` filtering** in both the main **Polls** workspace and the **Consensus Insights** view
- **Fast external data architecture**: lightweight ~58 KB `docs/index.html` shell fetching minified `docs/polls.json`
- **Strict statement-only word-boundary search** (`AI`, `US`, `EU`, `UK`, phrases, and author sources match cleanly without false-positive substring or quote matches)
- **Polite, sequential incremental scrapers** (`scrapers/`): single-threaded (`4.0s–4.8s` delay between requests), skip existing URLs, and stop immediately on HTTP `403` or `429`
