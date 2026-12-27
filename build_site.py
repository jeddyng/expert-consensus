#!/usr/bin/env python3
"""
Build the static Expert Consensus site from polls_data.json.
Outputs:
  - docs/index.html (with embedded __ARCHIVE_META__ and __INITIAL_POLLS__ for 0ms first paint)
  - docs/polls.json (minified core surveys with precomputed _slug/maj/cohort/sourceType/qc, quotes stripped)
  - docs/quotes.json (lazy-loaded { "<slug>-<qIdx>": [...] } expert quote map)
"""

import json
import os
import re
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(SCRIPT_DIR, 'polls_data.json')
OUT_DIR = os.path.join(SCRIPT_DIR, 'docs')

PANEL_COHORTS = {
    'US': 'US economists',
    'Europe': 'European economists',
    'Finance': 'financial economists',
    'FT-Booth Macro': 'macroeconomists',
    'AEA Survey': 'AEA economists',
    'US Labor & Public Econ': 'US labor & public economists',
    'Social Discounting Survey': 'social discounting economists',
    'Cross-National Economists (1984 AER)': 'economists (5-nation sample)',
    'Environmental & Resource Economists': 'environmental & resource economists',
    'UK': 'UK economists',
    'Germany': 'German economists',
    'Switzerland': 'Swiss economists',
    'Australia': 'Australian economists',
    'New Zealand': 'New Zealand economists',
    'Czech Economists': 'Czech economists',
    'European Economic Panel (PEI & IfW Kiel)': 'European economists',
    'Global Economists (19-Country Survey)': 'economists across 19 countries',
    'Foreign Affairs': 'foreign policy scholars',
    'Bright Line Watch': 'US political scientists',
    'TRIP IR Panel': 'international relations scholars',
    'Middle East Scholar Barometer': 'Middle East scholars',
    'CivicPulse Local Policymakers': 'US local policymakers',
    'US Police Officers (Pew)': 'US police officers',
    'Policy Impacts Library': 'causal MVPF policy evaluations',
    'WSIPP Benefit-Cost': 'meta-analytic benefit-cost evaluations',
    'US Law Professors': 'US law professors',
    'BLW Legal Panel': 'law professors & judges',
    'Global Law Professors': 'global law professors',
    'PhilPapers Survey': 'philosophers',
    'APS / Physics Magazine': 'physicists',
    'Nature Quantum Survey': 'quantum physicists & researchers',
    'ASA Sociologists': 'ASA sociological theorists',
    'US University Sociologists': 'US sociologists',
    'US Anthropologists': 'US anthropologists',
    'US Anthropologists (Race & Genetics)': 'anthropologists',
    'Sociology of Religion Scholars': 'sociology of religion scholars',
    'Leading Criminologists': 'leading criminologists',
    'IUSSP Global Demographers': 'global demographers',
    'Eyewitness Psychology': 'eyewitness memory scientists',
    'Teen Digital Tech Panel': 'youth digital tech researchers',
    'Intelligence Research': 'intelligence researchers',
    'Personality Disorder Experts': 'personality disorder experts',
    'Memory Science vs. Clinicians': 'memory scientists & clinicians',
    'APA Psychologists (Parenting Policy)': 'APA psychologists',
    'Practicing Psychologists (DSM-5)': 'practicing psychologists',
    'US University Faculty (FIRE)': 'US university faculty',
    'US Faculty on AI (AAC&U / Elon)': 'US university faculty',
    'Global Journalists (WJS)': 'journalists across 73 countries',
    'Global Neuroscientists': 'neuroscientists',
    'US Bioethicists (VIBeS)': 'US bioethicists',
    'Human Genetics & Gene Editing': 'genetics & CRISPR specialists',
    'Invasion & Conservation Biology': 'invasion & conservation biologists',
    'Conservation Evidence (University of Cambridge)': 'conservation evidence Delphi panels (University of Cambridge)',
    'Animal Behavior & Consciousness Researchers': 'animal-behavior researchers',
    'US Physicians (JAMA Cost Control)': 'US physicians',
    'Global Physicians (17-Country Survey)': 'physicians across 17 countries',
    'Medscape Physician Ethics': 'US physicians',
    'NEJM Catalyst Insights Council': 'clinicians & healthcare leaders',
    'Dietary Protein Workshop': 'nutrition scientists',
    'Sleep Medicine Experts': 'sleep scientists',
    'Stretching Consensus Panel (Warneke et al.)': 'stretching exercise researchers',
    'ADA Clinical Evaluators (ACE)': 'US dentists',
    'Dental Practitioners (SDF / Amalgam)': 'dental practitioners',
    'AAAS Scientists': 'AAAS scientists',
    'Harvard HICRC Firearms': 'firearms & injury researchers',
    'Theoretical CS & Math (SIGACT)': 'TCS & math researchers',
    'Research Mathematicians (EMS)': 'research mathematicians',
    'ML Researchers (NeurIPS/ICML)': 'ML researchers',
    'Software Engineering Research': 'software engineering researchers',
    'Cybersecurity Experts (Google/SOUPS)': 'cybersecurity experts',
    'US AI Experts (Pew Research)': 'US AI experts',
    'Stack Overflow Developer Survey': 'software developers',
    'IEEE Power & Energy Society': 'power & energy engineers',
    'Climate Policy Researchers': 'climate policy scientists',
    'OECD Paris Agreement Experts': 'climate policy officials & experts',
    'Autonomous Vehicle Specialists': 'autonomous vehicle specialists',
    'CEO Pay Survey (Edmans, Gosling & Jenter)': 'corporate directors & investors',
    'Corporate Financial Executives (Graham et al.)': 'financial executives & CFOs',
    'Valuation Specialists (Mukhlynina & Nyborg)': 'valuation practitioners',
    'CFA Institute': 'CFA charterholders & investors',
    'SMU Fair Value Survey': 'accounting & finance stakeholders',
    'Accounting Faculty (KPMG–AAA)': 'US accounting faculty',
    'U.S. District Judges (USSC)': 'federal district judges',
    'Federal Judges (FJC Evidence Rules)': 'federal district judges',
    'Congressional Drafters (Gluck & Bressman)': 'congressional drafters & legislative counsel',
    'Software IP Attorneys vs. Developers': 'IP attorneys & software developers',
    'Bain Management Tools & Trends': 'global executives & managers',
    'Danish Surgeons (Appendicitis)': 'Danish surgical clinicians',
    'US Physicians (Overtreatment)': 'US physicians & surgeons',
    'Italian Public Health Professionals': 'Italian public health professionals',
    'California Dentists (Sugar & Policy)': 'California practicing dentists',
    'Norwegian Veterinarians (Assisted Dying)': 'Norwegian veterinarians',
    'Infrastructure Sustainability Engineers': 'AEC infrastructure professionals',
    'US Immigration Experts (Hoover)': 'US immigration scholars & policy experts',
    'Antitrust Economists (ABA Task Force)': 'antitrust economists',
    'Emotion Scientists (Ekman Survey)': 'quantitative emotion scientists',
    'Academic Dermatologists (JAAD Delphi)': 'cosmetic & clinical dermatologists',
    'US Pediatricians (Spanking & Fever)': 'US & international pediatricians',
    'Geriatric Deprescribing Panel': 'geriatric clinicians & pharmacists',
    'Orthopedic & Surgical Panels': 'orthopedic & rhinoplasty surgeons',
    'Agronomy & Soil Science Experts': 'UK agronomists & root-crop specialists',
    'Clinical Trial Statisticians (Hemming et al.)': 'clinical trial statisticians',
    'Elite S&C Coaches (Luders Delphi)': 'elite strength & conditioning coaches',
    'Cardiologists (Singapore ACS Consensus)': 'interventional & clinical cardiologists',
    'Plant Scientists (Plant Intelligence Survey)': 'plant biologists & ecologists',
    'Finland (Ekonomistikone)': 'Finnish academic economists',
    'Netherlands (Me Judice)': 'Dutch academic economists',
    'France (TSE / Wasmer-Mayer)': 'French academic economists',
    'Sweden (IFN Social Scientists)': 'Swedish academic economists & social scientists',
    'Consciousness Scientists (ASSC)': 'consciousness scientists',
    'Gun Policy Experts (RAND)': 'gun policy experts',
    'Corporate Directors (ECGI)': 'corporate directors across 23 countries',
    'AI Researchers (AI Impacts ESPAI)': 'published AI researchers',
    'IPCC Climate Scientists (Guardian)': 'IPCC climate lead authors & review editors',
    'USPSTF Clinical Evidence': 'USPSTF clinical evidence reviews',
    'EEF Teaching & Learning Toolkit': 'EEF meta-analytic education reviews',
    'Social Programs That Work': 'RCT-backed social program evaluations',
    'NIJ CrimeSolutions': 'NIJ CrimeSolutions program evaluations',
    'CDC Community Guide (CPSTF)': 'CPSTF public health systematic reviews',
    'Growth vs. Environment Scientists': 'researchers across 7 disciplines (economics & environmental sci)',
    'Economics Observatory (Clark vs. Public)': 'Clark Center economists vs. US public',
    'CSIS ChinaPower Expert Survey': 'former USG officials, China scholars & policy analysts',
    'NYU Policy Integrity Climate Economists': 'PhD climate-economics journal authors',
    'Uruguay Economists Survey (UdelaR)': 'Uruguayan economics graduates',
    'NABE Economic Policy Survey': 'NABE business & policy economists',
    'GovAI Safety & Governance Survey': 'AGI lab, academic & civil society experts',
    'HKS Misinformation Experts': 'misinformation researchers, fact checkers & journalists',
    'Chatham House / UNEP Plastics Delphi': 'UNEP INC-3 nominated chemical & plastics experts',
    'AI Reliability & Security Research Delphi': 'AI reliability & security researchers',
    'RAND Back Pain Appropriateness Panel': 'multidisciplinary spinal pain specialists',
    'NBER SNAP Nutrition Experts': 'economics & public health researchers',
    'Drug Harms MCDA Panels': 'addiction psychiatrists, toxicologists & harm-reduction experts',
    'Food Science & Nutrition Delphis': 'public health nutrition researchers & policy experts',
    'Society of Toxicology (GMU CMPA)': 'Society of Toxicology members (N = 937)',
    'Defense Priorities Taiwan Survey': 'U.S. national security & defense experts (N = 51)',
    'Sports Science Position Stands (ISSN / IUSCA)': 'exercise physiologists, sports nutritionists & hypertrophy researchers',
    'Strength & Hypertrophy Expert Panels': 'pro S&C coaches & resistance-training Delphi panelists',
    'Sports Medicine & Concussion Panels': 'IOC injury-prevention & sports concussion consensus panelists',
    'Choosing Wisely Canada': 'Canadian medical specialty societies & clinical committees',
    'NICE Do Not Do Recommendations': 'UK NICE clinical guideline development committees',
    'Medical Reversals Clearinghouse (eLife / BMJ)': 'systematic RCT audits of NEJM, JAMA, Lancet & COVID-19 guidance',
    'National Sleep Foundation Panel': 'sleep physiology & clinical medicine panelists (N = 18)',
    'Biomarkers of Aging Delphi': 'geroscience & aging biomarker researchers (N = 116 R1 / 60 R3)',
    'Vaping & Tobacco Cessation Delphi': 'tobacco-control, public health & clinical experts (N = 40)',
    'Clinical Psychiatry Delphis': 'APAC & international clinical psychiatry Delphi panelists',
    'Childhood Fluoride Consensus Panel': 'international dental public health experts (n = 21)',
    'Worlds of Journalism Study (WJS3)': 'working journalists across 75 countries (N = 32,354)',
    'Pew Research Journalists Survey': 'U.S. journalists (N = 11,889) paired with U.S. adults (N = 9,388 / 10,441)',
    'The American Journalist Study': 'full-time U.S. journalists (N = 1,600, Newhouse / Indiana)',
    'World Federation of Science Journalists (WFSJ)': 'science journalists across 82 countries (n = 505)',
    'CNTI Global Journalists AI Survey': 'journalists across 63 countries (N = 433)',
    'Media Insight Project (API / AP-NORC)': 'newsroom journalists (N = 1,127) paired with U.S. adults (N = 2,019)',
    'IFCN / Poynter Fact-Checkers': 'IFCN Code of Principles signatory fact-checkers across 71 countries (n = 141)',
    'Happiness Research (Delphi)': 'empirical happiness researchers (n = 14, EHERO 3-round Delphi)',
    'Well-Being & Income Research': 'empirical well-being researchers across large-scale experience sampling and preregistered reviews',
    'Political Polarization Intervention Mega-Study': 'polarization academics (n = 98) & practitioners (n = 51) evaluating 25 interventions (N = 32,059)',
    'I/O Psychology (Sackett & Selection Panels)': 're-analyzed personnel selection meta-analyses (Sackett et al. 2022)',
    'Loneliness & Social Isolation Delphi': 'randomized loneliness-intervention trials (Masi et al. meta-analysis)',
    'Gender-Affirming & Pediatric Clinicians': 'general pediatricians, WPATH SOC-8 consensus panels & WHO ICD-11 clinical experts',
    'Astrobiology Consensus Panel': 'astrobiologists (N = 521) and non-astrobiologist scientists (N = 534)',
    'Academic Biologists (Life Beginning Survey)': 'academic biologists across 1,058 institutions worldwide (N = 5,577)',
    'Austrian Economists (Frey et al.)': 'Austrian academic and policy economists (N = 88–91)',
    'Elite Scientists Religion Survey (NAS)': 'U.S. National Academy of Sciences members (1914–1998)',
    'Metascience & Reproducibility Surveys': 'natural and biomedical researchers (Nature N = 1,576; Biomedical follow-up N = 1,630)',
    'Forensic Science Validity (PCAST & Jurors)': 'U.S. PCAST scientific working group and forensic juror calibration studies',
    'Cornell Health Policy Insight Panel': 'leading U.S. health-policy researchers and economists (Cornell HPIP, N = 58–61 per poll)',
    'Venezuela Economists Panel (Prodavinci)': 'Venezuelan academic and policy economists (Prodavinci Panel, N = 24–35)',
    'Turkish Economists (Çevik & Umutlu)': 'academic economists at Turkish universities (n = 438)',
    'Mexican Economists (Andere et al.)': 'economic science academics in Mexico (N = 265)',
    'ITIF / GTIPA Think Tanks': 'global innovation and trade policy think tanks across 25 countries (N = 32)',
    'Council on Foreign Relations (Pew / CFR)': 'Council on Foreign Relations members (N = 1,838) paired with U.S. public (N = 2,003)',
    'U.S. Sworn Police Officers (Pew Research)': 'U.S. sworn police officers across 54 departments (N = 7,917) paired with U.S. adults (N = 4,538)',
    'U.S. K–12 Teachers (Pew Research)': 'U.S. public K–12 teachers (N = 2,531)',
    'U.S. Military Veterans (Pew Research)': 'U.S. military veterans (N = 1,284)',
    'INET International Economists': 'international economists across 19 countries (N = 2,263–2,396)',
    'U.S. College Provosts (Gallup / IHE)': 'U.S. college and university chief academic officers / provosts (N = 475)',
    'Private Equity & Venture Capital Investors (Gompers et al.)': 'private equity buyout partners (N = 79 firms) and institutional venture capitalists (N = 885 VCs)',
    'Institutional Investors (Governance & Climate)': 'institutional investors, finance faculty & regulators on governance and climate risk (N = 143–861)',
    'Asset Pricing Investor Field Tests (Choi et al.)': 'U.S. millionaire (N = 2,484) and representative retail equity investors (N = 1,013) testing asset pricing',
    'Investment Banking Fairness & M&A Audits': 'SEC fairness opinions (N = 899 targets) and M&A advisory track records (15,344 deals / 143 banks)',
    'Investment Bankers & IPO Practitioners': 'IPO CEOs/CFOs (N = 46), M&A financial advisors (N = 10–20) & investment bankers (N = 140)',
    'European & Global Valuation Practitioners': 'European valuation experts (N = 356) & global ERP survey respondents (1,593 emails / 97 countries)',
    'Buy-Side & Sell-Side Equity Analysts': 'Sell-side (N = 365) & buy-side (N = 344) equity analysts',
    'SESP Social Psychologists': 'Experimental social psychologists (SESP, N = 335)',
    'American Meteorological Society (AMS)': 'AMS meteorologists & atmospheric scientists (N = 4,092)',
    'WMO Tropical Cyclone Specialists': 'WMO/WWRP hurricane & typhoon specialists (N = 11)',
    'ICS Stratigraphy & Anthropocene Panels': 'Anthropocene Working Group (N = 33) vs. ICS SQS stratigraphers (N = 18)',
    'Urban Planning & Walkability Delphis': 'Urban planning (N = 11) & aging walkability (N = 20–28) Delphi experts',
    'IAU General Assembly Astronomers': 'IAU 26th General Assembly voting astronomers (N = 424)',
    'Cosmology & Astrophysics Evidence Audits': 'Statistical audit of 216 published H0 measurements (2012–2022)',
    'Macroeconomic Meta-Analyses': 'Meta-analysis of 48 primary debt-growth studies (826 estimates)',
    'Political Psychology Meta-Analyses': 'Partisan bias meta-analysis (k = 51, N > 18,000) vs. ideological asymmetry reviews',
    'Cross-Cultural Values & Morality Audits': 'Cross-cultural surveys (63–82 nations), 60-society eHRAF & MFQ replication (N = 11,496)',
    'Habit Formation Behavioral Science': 'Habit meta-analysis (N = 2,601), UCL real-world study & PNAS ML audit (N = 33,234)',
    'Swedish Riksdag & Panel of Politicians': 'Swedish MPs & elected officials (Riksdag & Panel of Politicians)',
    'PARTIREP Comparative MP Survey': 'national & regional MPs across 15 democracies (N = 2,045)',
    'EPRG European Parliament (MEP) Survey': 'Members of the European Parliament (4 Waves, 2000–2015)',
    'UK Members of Parliament (Ipsos)': 'UK Members of Parliament contrasted with British public (Ipsos)',
    'U.S. State Legislators & Congressional Staff': 'U.S. state legislative candidates (N = 1,907) & DC Congressional staff (N = 436)',
    'Greece (KEFiM)': 'Greek academic & policy economists (KEFiM Panel)',
    'Global Economists (Andre & Falk)': 'global academic economists (N > 10,000)',
    'Human Rights Measurement Initiative (HRMI)': 'in-country human rights lawyers & monitors across 39 countries',
    'Supreme Court Judges (Transnational & Bioethics)': 'Supreme Court judges & legal practitioners (Romania & 10 common-law courts)',
    'Arab Center for Rule of Law & Integrity (ACRLI)': 'Egyptian judges (N = 80) & lawyers (N = 120) in Cairo & Alexandria',
    'NLP Community Metasurvey (ACL)': 'published ACL / NLP researchers',
    'AI Alignment & Sycophancy Experts': 'AI sycophancy & alignment researchers',
    'Frontier AI R&D Researchers': 'frontier AI lab & academic researchers',
    'Quantum Foundations Physicists': 'quantum foundations & university physicists',
    'Particle & Cosmology Vacuum Panel': 'quantum field theory & cosmology vacuum-decay specialists',
    'Biogerontology & Aging Scientists': 'aging-biology & biogerontology researchers',
    'C-SCOPE Scientific Consensus Pilot': 'academic scientists across 30 universities (12 countries)',
    'US Economics Professors (Klein et al.)': 'US economics professors (Klein, Davis & Hedengren)',
    'SAEE Economists vs. Public (Kaiser / Caplan)': 'PhD economists (N = 250) vs. US public (N = 1,510)',
    'Sapienza & Zingales (IGM vs. Public)': 'IGM economic experts vs. US Financial Trust Index public',
    'Presidential Historians (C-SPAN)': 'US presidential historians & biographers (C-SPAN 2021, N = 142)',
    'Sociology & Social Science Many-Analysts': 'sociology & social science research teams (73 teams, 161 analysts)',
    'Biophysics & Bioimaging Consortia (MISEV / ITRUSST)': 'extracellular-vesicle biophysicists (N ≈ 1,000) & ultrasound safety experts',
    'European Cardiologists (EHRA / ESC)': 'European cardiologists & electrophysiologists (EHRA, N = 181–184)',
    'Running & Endurance Science Panels': 'running footwear, endurance & sports-medicine Delphi panels',
    'Clinical & Medical Nutrition Delphis': 'clinical nutritionists, physicians & medical educators',
    'Linguistics & Language Science (Grambank / CATALISE)': 'comparative linguists (Grambank) & language-disorder specialists (N = 59)',
    'Zoo Keepers & Captive Wildlife Staff': 'zoo keepers & captive wildlife staff (N = 116–177)',
    'Wildlife Biologists & Zoology Policy Panels': 'wildlife biologists, ecologists & megafauna policy specialists',
    'Earth Scientists & Geologists': 'Earth scientists & climatologists (Doran, Verheggen, Pew, Carlton, Cook)',
    'Global Bond Issuers (Green & Sovereign)': 'corporate, municipal & sovereign green bond issuers (N = 86)',
    'Global Public Health Experts (Nature Delphi)': 'public health experts across 112 countries (Nature Delphi, N = 386)',
    'Neonatology & Infant Care Consensus Panels': 'international neonatologists & pediatric care Delphi panels (LiST / WHO)',
    'Animal Welfare & Veterinary Ethics Panels': 'animal welfare scientists & veterinary ethics Delphi panels',
    'American Economic Historians (Whaples 1995)': 'economic historians (EHA PhDs: economists vs. historians, N = 85)',
    'IGM Consensus & Polarization Audit (Gordon & Dahl)': 'IGM Economic Experts Panel audit (N = 41 economists, 80 polls)',
    'Clinical & Medical Meta-Analyses': 'clinical RCT & network meta-analyses (Lancet, BMJ, Cochrane, World Psychiatry)',
    'Nutrition & Lifestyle Meta-Analyses': 'nutrition, sleep & lifestyle meta-analyses / umbrella reviews (BMJ, JAMA, JAHA)',
    'Sports & Exercise Meta-Analyses': 'resistance training & sports-science RCT meta-analyses (BJSM)',
    'Psychiatry & Behavioral Meta-Analyses': 'clinical psychology, meditation & developmental meta-analyses (JAMA, JFP)',
    'Criminology & Policing Meta-Analyses (Campbell)': 'Campbell Systematic Reviews experimental & quasi-experimental meta-analyses',
    'Climate & Energy Policy Meta-Analyses': 'causal ex-post climate & carbon-pricing meta-analyses (Nature Comms)',
    'Replicability & Metascience Audits': 'large-scale replication & meta-analysis bias audits (Science, Nature Human Behaviour)',
    'Global Philosophers on Moral Expertise': 'published philosophers across 96 countries (N = 4,087)',
    'Ethics Professors vs. Non-Ethicist Academics (Schwitzgebel & Rust)': 'US ethics professors (N = 198), non-ethicist philosophers (N = 208) & non-philosophy professors (N = 167)',
    'AAAI AI Researchers (2025 Presidential Panel)': 'AAAI AI researchers (N = 475: 67% academia, 19% corporate research)',
    'AI Existential Risk Survey (Field 2025)': 'AI/ML academics, industry ML engineers & AI safety researchers (N = 111)',
    'Global Wind Energy Experts (LBNL / IEA Wind)': 'global wind energy experts across industry, academia & government (N = 140)',
    'Carbon Dioxide Removal & Weathering Experts': 'geochemistry, climate & energy carbon-removal specialists (ERW N = 20; ENGIE Delphi N = 15)',
    'Historical & Colonial Economics Meta-Analyses': 'quantitative economic history, institutions & colonial-legacy meta-analyses',
    'Economic History & Cliometrics Audits': 'systematic empirical audits & replication reviews in economic history',
    'Labor, Development & Public Finance Meta-Analyses': 'econometric meta-regression analyses (labor, fiscal, aid, trade & development)',
    'Education & Learning Meta-Analyses': 'education, cognitive training & learning-science meta-analyses (Campbell, Psych. Bull.)',
    'Political Science, Media & Sociology Meta-Analyses': 'political science, communication & sociology meta-analyses',
    'Management, Work & Finance Meta-Analyses': 'workplace, corporate governance & sustainable finance meta-analyses',
    'AI, Computing & HCI Meta-Analyses': 'human-AI interaction, medical AI & computing meta-analyses',
    'Ecology, Agriculture & Earth Science Meta-Analyses': 'agricultural, environmental & climate-sensitivity meta-analyses',
    'Genetics & Evolutionary Biology Meta-Analyses': 'twin-study & behavioral-genetics meta-analyses (Nature Genetics)',
    'Law & Justice Meta-Analyses': 'eyewitness, jury & legal-psychology meta-analyses',
    'Public Policy & Social Program Meta-Analyses': 'early-childhood, transfer & social-program meta-analyses',
    'US What Works Clearinghouse (WWC)': 'US Dept. of Education WWC RCT evidence reviews',
    'J-PAL Policy Insights': 'J-PAL global randomized evaluation syntheses',
    'Copenhagen Consensus Center': 'Copenhagen Consensus SDG benefit-cost analyses',
    'Water, Fisheries & Climate Audits': 'multi-study resource, water, fisheries & climate audits',
    'Comparative Democracy & Governance Audits': 'cross-national democratic-institution empirical audits',
    'Higher Education & Labor Economics Audits': 'causal admin-data & field-audit labor/education studies',
    'Presidential Greatness Project (APSA)': 'APSA presidential scholars (N = 154)',
    'Siena College Presidential Experts': 'Siena College historians & political scientists (N = 141)',
    'ArchaeoGLOBE Archaeologists (Science)': 'global archaeologists (N = 255 across 146 regions)',
    'World Management Survey (LSE / Stanford)': 'manufacturing firms & hospitals (15,489+ interviews)',
    'Terrorism Consensus Panel (Schmid)': 'terrorism scholars & practitioners (3 consultation rounds)',
    'Poland (Panel Ekonomistów „Rzeczpospolitej”)': 'Polish academic & chief economists',
    'National Tax Association Economists (Slemrod)': 'National Tax Association public-finance economists',
    'AEA Gender & Economic Policy (May et al.)': 'AEA male & female economists (N = 143)',
    'Voting-Theory Specialists (Laslier)': 'social-choice & voting-theory specialists (N = 22)',
    'Dyslexia Delphi Consensus (JCPP 2025)': 'dyslexia academics, psychologists & educators (N = 58)',
    'Global Biodiversity Experts (Isbell et al.)': 'global biodiversity scientists across 187 countries (N = 3,331)',
    'European Toxicologists vs. Public (ETH Zurich)': 'European risk assessors (N = 131) vs. public (N = 965–5,631)',
    'Planetary Science Taxonomy Audit (Metzger et al.)': 'planetary-science taxonomy & bibliometric audit',
    'US Health Economists (Morrisey & Cawley)': 'US academic health economists (iHEA / AcademyHealth)',
    'Menino Survey of Mayors (Boston University)': 'sitting U.S. mayors of cities over 75,000 (Boston University, N = 115)',
    'Federal Judges (FJC Civil Trials & Rule 11)': 'active & senior U.S. district judges (FJC, N = 278–303)',
    'State Sentencing Judges (Virginia NVRA)': 'Virginia Circuit Court felony sentencing judges (Monahan, Metz & Garrett 2018, N = 85)',
    'Quality of Government (QoG) Expert Survey': 'country bureaucracy & public-administration experts across 115+ nations (QoG Wave III, N = 822 / 996)',
    'Ice-Sheet & Sea-Level Experts (Bamber SEJ)': 'Greenland & Antarctic ice-sheet experts (Cooke structured expert judgment, N = 22)',
    'Coral Reef & Marine Scientists (Eddy et al.)': 'coral reef scientists (N = 133), marine students, managers & divers (N = 195)',
    'Evolutionary Medicine Experts (Grunspan Delphi)': 'evolutionary biology & medicine scholars (4-round Delphi, N = 46)',
    'Disorders of Consciousness Clinical Audits (Laureys et al.)': 'clinical consensus vs. repeated CRS-R bedside audits (N = 137 brain-injured patients)',
    'WHO Foodborne Disease Experts (FERG)': 'WHO global foodborne-disease & source-attribution experts across 14 subregions (N = 72)',
    'International Cancer Microbiome Consortium (ICMC)': 'international oncology & microbiome specialists (ICMC roundtable, N = 18 / 16 voters)',
    'Energy & Decarbonization Expert Elicitations': 'energy-technology & geologic CCS structured expert elicitation panels (PNAS)',
    'Psychotherapy Expert Delphi (Norcross et al.)': 'psychotherapy researchers & clinical leaders (Norcross decennial e-Delphi, N = 56)',
    'Cognitive Performance Experts (RDoC Delphi)': 'performance neuroscience, defense, civilian high-stakes & elite-sport experts (N = 68)',
}

PANEL_SOURCE_TYPES = {
    'Policy Impacts Library': 'clearinghouse',
    'WSIPP Benefit-Cost': 'clearinghouse',
    'CivicPulse Local Policymakers': 'practitioner',
    'US Police Officers (Pew)': 'practitioner',
    'Practicing Psychologists (DSM-5)': 'practitioner',
    'Global Journalists (WJS)': 'practitioner',
    'US Physicians (JAMA Cost Control)': 'practitioner',
    'Global Physicians (17-Country Survey)': 'practitioner',
    'Medscape Physician Ethics': 'practitioner',
    'NEJM Catalyst Insights Council': 'practitioner',
    'ADA Clinical Evaluators (ACE)': 'practitioner',
    'Dental Practitioners (SDF / Amalgam)': 'practitioner',
    'IEEE Power & Energy Society': 'practitioner',
    'OECD Paris Agreement Experts': 'practitioner',
    'Stack Overflow Developer Survey': 'practitioner',
    'Cybersecurity Experts (Google/SOUPS)': 'practitioner',
    'Corporate Financial Executives (Graham et al.)': 'practitioner',
    'Valuation Specialists (Mukhlynina & Nyborg)': 'practitioner',
    'CFA Institute': 'practitioner',
    'SMU Fair Value Survey': 'practitioner',
    'CEO Pay Survey (Edmans, Gosling & Jenter)': 'practitioner',
    'U.S. District Judges (USSC)': 'practitioner',
    'Federal Judges (FJC Evidence Rules)': 'practitioner',
    'Congressional Drafters (Gluck & Bressman)': 'practitioner',
    'Software IP Attorneys vs. Developers': 'practitioner',
    'Bain Management Tools & Trends': 'practitioner',
    'Danish Surgeons (Appendicitis)': 'practitioner',
    'US Physicians (Overtreatment)': 'practitioner',
    'Italian Public Health Professionals': 'practitioner',
    'California Dentists (Sugar & Policy)': 'practitioner',
    'Norwegian Veterinarians (Assisted Dying)': 'practitioner',
    'Infrastructure Sustainability Engineers': 'practitioner',
    'Antitrust Economists (ABA Task Force)': 'practitioner',
    'Academic Dermatologists (JAAD Delphi)': 'practitioner',
    'US Pediatricians (Spanking & Fever)': 'practitioner',
    'Geriatric Deprescribing Panel': 'practitioner',
    'Orthopedic & Surgical Panels': 'practitioner',
    'Agronomy & Soil Science Experts': 'practitioner',
    'Elite S&C Coaches (Luders Delphi)': 'practitioner',
    'Cardiologists (Singapore ACS Consensus)': 'practitioner',
    'Corporate Directors (ECGI)': 'practitioner',
    'USPSTF Clinical Evidence': 'clearinghouse',
    'EEF Teaching & Learning Toolkit': 'clearinghouse',
    'Social Programs That Work': 'clearinghouse',
    'NIJ CrimeSolutions': 'clearinghouse',
    'CDC Community Guide (CPSTF)': 'clearinghouse',
    'Growth vs. Environment Scientists': 'academic',
    'Economics Observatory (Clark vs. Public)': 'academic',
    'CSIS ChinaPower Expert Survey': 'academic',
    'NYU Policy Integrity Climate Economists': 'academic',
    'Uruguay Economists Survey (UdelaR)': 'academic',
    'NABE Economic Policy Survey': 'practitioner',
    'GovAI Safety & Governance Survey': 'academic',
    'HKS Misinformation Experts': 'academic',
    'Chatham House / UNEP Plastics Delphi': 'academic',
    'AI Reliability & Security Research Delphi': 'academic',
    'RAND Back Pain Appropriateness Panel': 'academic',
    'NBER SNAP Nutrition Experts': 'academic',
    'Drug Harms MCDA Panels': 'academic',
    'Food Science & Nutrition Delphis': 'academic',
    'Society of Toxicology (GMU CMPA)': 'academic',
    'Defense Priorities Taiwan Survey': 'academic',
    'Sports Science Position Stands (ISSN / IUSCA)': 'academic',
    'Strength & Hypertrophy Expert Panels': 'practitioner',
    'Sports Medicine & Concussion Panels': 'academic',
    'Choosing Wisely Canada': 'clearinghouse',
    'NICE Do Not Do Recommendations': 'clearinghouse',
    'Conservation Evidence (University of Cambridge)': 'clearinghouse',
    'Medical Reversals Clearinghouse (eLife / BMJ)': 'clearinghouse',
    'National Sleep Foundation Panel': 'academic',
    'Biomarkers of Aging Delphi': 'academic',
    'Vaping & Tobacco Cessation Delphi': 'academic',
    'Clinical Psychiatry Delphis': 'academic',
    'Childhood Fluoride Consensus Panel': 'academic',
    'Worlds of Journalism Study (WJS3)': 'academic',
    'Pew Research Journalists Survey': 'academic',
    'The American Journalist Study': 'academic',
    'World Federation of Science Journalists (WFSJ)': 'academic',
    'CNTI Global Journalists AI Survey': 'academic',
    'Media Insight Project (API / AP-NORC)': 'academic',
    'IFCN / Poynter Fact-Checkers': 'practitioner',
    'Happiness Research (Delphi)': 'academic',
    'Well-Being & Income Research': 'academic',
    'Political Polarization Intervention Mega-Study': 'academic',
    'I/O Psychology (Sackett & Selection Panels)': 'meta',
    'Loneliness & Social Isolation Delphi': 'meta',
    'Gender-Affirming & Pediatric Clinicians': 'practitioner',
    'Astrobiology Consensus Panel': 'academic',
    'Academic Biologists (Life Beginning Survey)': 'academic',
    'Austrian Economists (Frey et al.)': 'academic',
    'Elite Scientists Religion Survey (NAS)': 'academic',
    'Metascience & Reproducibility Surveys': 'academic',
    'Forensic Science Validity (PCAST & Jurors)': 'clearinghouse',
    'Cornell Health Policy Insight Panel': 'academic',
    'Venezuela Economists Panel (Prodavinci)': 'academic',
    'Turkish Economists (Çevik & Umutlu)': 'academic',
    'Mexican Economists (Andere et al.)': 'academic',
    'ITIF / GTIPA Think Tanks': 'practitioner',
    'Council on Foreign Relations (Pew / CFR)': 'practitioner',
    'U.S. Sworn Police Officers (Pew Research)': 'practitioner',
    'U.S. K–12 Teachers (Pew Research)': 'practitioner',
    'U.S. Military Veterans (Pew Research)': 'practitioner',
    'INET International Economists': 'academic',
    'U.S. College Provosts (Gallup / IHE)': 'practitioner',
    'Private Equity & Venture Capital Investors (Gompers et al.)': 'practitioner',
    'Institutional Investors (Governance & Climate)': 'practitioner',
    'Asset Pricing Investor Field Tests (Choi et al.)': 'practitioner',
    'Investment Banking Fairness & M&A Audits': 'clearinghouse',
    'Investment Bankers & IPO Practitioners': 'practitioner',
    'European & Global Valuation Practitioners': 'practitioner',
    'Buy-Side & Sell-Side Equity Analysts': 'practitioner',
    'SESP Social Psychologists': 'academic',
    'American Meteorological Society (AMS)': 'academic',
    'WMO Tropical Cyclone Specialists': 'academic',
    'ICS Stratigraphy & Anthropocene Panels': 'academic',
    'Urban Planning & Walkability Delphis': 'academic',
    'IAU General Assembly Astronomers': 'academic',
    'Cosmology & Astrophysics Evidence Audits': 'clearinghouse',
    'Macroeconomic Meta-Analyses': 'meta',
    'Political Psychology Meta-Analyses': 'meta',
    'Cross-Cultural Values & Morality Audits': 'clearinghouse',
    'Habit Formation Behavioral Science': 'clearinghouse',
    'Swedish Riksdag & Panel of Politicians': 'practitioner',
    'PARTIREP Comparative MP Survey': 'practitioner',
    'EPRG European Parliament (MEP) Survey': 'practitioner',
    'UK Members of Parliament (Ipsos)': 'practitioner',
    'U.S. State Legislators & Congressional Staff': 'practitioner',
    'Greece (KEFiM)': 'academic',
    'Global Economists (Andre & Falk)': 'academic',
    'Human Rights Measurement Initiative (HRMI)': 'practitioner',
    'Supreme Court Judges (Transnational & Bioethics)': 'practitioner',
    'Arab Center for Rule of Law & Integrity (ACRLI)': 'practitioner',
    'NLP Community Metasurvey (ACL)': 'academic',
    'AI Alignment & Sycophancy Experts': 'academic',
    'Frontier AI R&D Researchers': 'academic',
    'Quantum Foundations Physicists': 'academic',
    'Particle & Cosmology Vacuum Panel': 'academic',
    'Biogerontology & Aging Scientists': 'academic',
    'C-SCOPE Scientific Consensus Pilot': 'academic',
    'US Economics Professors (Klein et al.)': 'academic',
    'SAEE Economists vs. Public (Kaiser / Caplan)': 'academic',
    'Sapienza & Zingales (IGM vs. Public)': 'academic',
    'Presidential Historians (C-SPAN)': 'academic',
    'Sociology & Social Science Many-Analysts': 'academic',
    'Biophysics & Bioimaging Consortia (MISEV / ITRUSST)': 'academic',
    'European Cardiologists (EHRA / ESC)': 'practitioner',
    'Running & Endurance Science Panels': 'academic',
    'Clinical & Medical Nutrition Delphis': 'practitioner',
    'Linguistics & Language Science (Grambank / CATALISE)': 'academic',
    'Zoo Keepers & Captive Wildlife Staff': 'practitioner',
    'Wildlife Biologists & Zoology Policy Panels': 'academic',
    'Earth Scientists & Geologists': 'academic',
    'Global Bond Issuers (Green & Sovereign)': 'practitioner',
    'Global Public Health Experts (Nature Delphi)': 'academic',
    'Neonatology & Infant Care Consensus Panels': 'practitioner',
    'Animal Welfare & Veterinary Ethics Panels': 'academic',
    'American Economic Historians (Whaples 1995)': 'academic',
    'IGM Consensus & Polarization Audit (Gordon & Dahl)': 'academic',
    'Clinical & Medical Meta-Analyses': 'meta',
    'Nutrition & Lifestyle Meta-Analyses': 'meta',
    'Sports & Exercise Meta-Analyses': 'meta',
    'Psychiatry & Behavioral Meta-Analyses': 'meta',
    'Criminology & Policing Meta-Analyses (Campbell)': 'meta',
    'Climate & Energy Policy Meta-Analyses': 'meta',
    'Replicability & Metascience Audits': 'meta',
    'Historical & Colonial Economics Meta-Analyses': 'meta',
    'Economic History & Cliometrics Audits': 'clearinghouse',
    'Labor, Development & Public Finance Meta-Analyses': 'meta',
    'Education & Learning Meta-Analyses': 'meta',
    'Political Science, Media & Sociology Meta-Analyses': 'meta',
    'Management, Work & Finance Meta-Analyses': 'meta',
    'AI, Computing & HCI Meta-Analyses': 'meta',
    'Ecology, Agriculture & Earth Science Meta-Analyses': 'meta',
    'Genetics & Evolutionary Biology Meta-Analyses': 'meta',
    'Law & Justice Meta-Analyses': 'meta',
    'Public Policy & Social Program Meta-Analyses': 'meta',
    'Global Philosophers on Moral Expertise': 'academic',
    'Ethics Professors vs. Non-Ethicist Academics (Schwitzgebel & Rust)': 'academic',
    'AAAI AI Researchers (2025 Presidential Panel)': 'academic',
    'AI Existential Risk Survey (Field 2025)': 'academic',
    'Global Wind Energy Experts (LBNL / IEA Wind)': 'academic',
    'Carbon Dioxide Removal & Weathering Experts': 'academic',
    'US What Works Clearinghouse (WWC)': 'clearinghouse',
    'J-PAL Policy Insights': 'clearinghouse',
    'Copenhagen Consensus Center': 'clearinghouse',
    'Water, Fisheries & Climate Audits': 'clearinghouse',
    'Comparative Democracy & Governance Audits': 'clearinghouse',
    'Higher Education & Labor Economics Audits': 'clearinghouse',
    'Presidential Greatness Project (APSA)': 'academic',
    'Siena College Presidential Experts': 'academic',
    'ArchaeoGLOBE Archaeologists (Science)': 'academic',
    'World Management Survey (LSE / Stanford)': 'clearinghouse',
    'Terrorism Consensus Panel (Schmid)': 'academic',
    'Poland (Panel Ekonomistów „Rzeczpospolitej”)': 'academic',
    'National Tax Association Economists (Slemrod)': 'academic',
    'AEA Gender & Economic Policy (May et al.)': 'academic',
    'Voting-Theory Specialists (Laslier)': 'academic',
    'Dyslexia Delphi Consensus (JCPP 2025)': 'academic',
    'Global Biodiversity Experts (Isbell et al.)': 'academic',
    'European Toxicologists vs. Public (ETH Zurich)': 'academic',
    'Planetary Science Taxonomy Audit (Metzger et al.)': 'clearinghouse',
    'US Health Economists (Morrisey & Cawley)': 'academic',
    'Menino Survey of Mayors (Boston University)': 'practitioner',
    'Federal Judges (FJC Civil Trials & Rule 11)': 'practitioner',
    'State Sentencing Judges (Virginia NVRA)': 'practitioner',
    'Quality of Government (QoG) Expert Survey': 'academic',
    'Ice-Sheet & Sea-Level Experts (Bamber SEJ)': 'academic',
    'Coral Reef & Marine Scientists (Eddy et al.)': 'academic',
    'Evolutionary Medicine Experts (Grunspan Delphi)': 'academic',
    'Disorders of Consciousness Clinical Audits (Laureys et al.)': 'clearinghouse',
    'WHO Foodborne Disease Experts (FERG)': 'academic',
    'International Cancer Microbiome Consortium (ICMC)': 'academic',
    'Energy & Decarbonization Expert Elicitations': 'academic',
    'Psychotherapy Expert Delphi (Norcross et al.)': 'academic',
    'Cognitive Performance Experts (RDoC Delphi)': 'academic',
}


def slugify(d):
    base = re.sub(r'[^a-z0-9]+', '-', (str(d.get('panel', '')) + '-' + str(d.get('title', ''))).lower()).strip('-')
    return base or 'poll'


def compute_maj(c):
    if not c or not c.get('total'):
        return 'N/A'
    active = (c.get('total', 0) or 0) - (c.get('dna', 0) or 0) - (c.get('no', 0) or 0)
    if active <= 0:
        return 'N/A'
    ag = 100.0 * ((c.get('sa', 0) or 0) + (c.get('a', 0) or 0)) / active
    dg = 100.0 * ((c.get('sd', 0) or 0) + (c.get('d', 0) or 0)) / active
    u = 100.0 * (c.get('u', 0) or 0) / active
    if ag >= 70:
        return 'Strong Agree'
    if dg >= 70:
        return 'Strong Disagree'
    if ag >= 50:
        return 'Agree'
    if dg >= 50:
        return 'Disagree'
    if ag >= 40 and (ag - dg) >= 20:
        return 'Lean Agree'
    if dg >= 40 and (dg - ag) >= 20:
        return 'Lean Disagree'
    if u >= 40 and u > ag and u > dg:
        return 'Uncertain'
    return 'Mixed'


def compute_proviso_maj(p):
    if not p:
        return 'Mixed'
    if p.get('maj'):
        return p['maj']
    ag = (p.get('p_a', 0) or 0) + (p.get('p_ap', 0) or 0)
    dg = p.get('p_d', 0) or 0
    if ag >= 70:
        return 'Strong Agree'
    if dg >= 70:
        return 'Strong Disagree'
    if ag >= 50:
        return 'Agree'
    if dg >= 50:
        return 'Disagree'
    if ag >= 40 and (ag - dg) >= 20:
        return 'Lean Agree'
    if dg >= 40 and (dg - ag) >= 20:
        return 'Lean Disagree'
    return 'Mixed'


def date_sort_key(date_str):
    if not date_str:
        return 0
    for fmt in ('%B %d, %Y', '%b %d, %Y', '%Y-%m-%d', '%B %Y', '%Y'):
        try:
            return datetime.strptime(date_str.strip(), fmt).timestamp()
        except ValueError:
            continue
    return 0


def normalize_and_split(data):
    for s in data:
        for q in s.get('questions', []):
            q.pop('votes', None)
        if not s.get('topic'):
            s.pop('topic', None)
        if not s.get('panel'):
            s['panel'] = 'US'
        if not s.get('discipline'):
            s['discipline'] = 'Economics'
        if not s.get('source'):
            s['source'] = 'Clark Center' if 'kentclarkcenter.org' in s.get('url', '') else 'Partner Panel'
        if not s.get('cohort'):
            s['cohort'] = PANEL_COHORTS.get(s['panel'], 'experts')
        if not s.get('sourceType'):
            s['sourceType'] = PANEL_SOURCE_TYPES.get(s['panel'], 'academic')

    # Sort newest first deterministically
    data.sort(key=lambda s: date_sort_key(s.get('date', '')), reverse=True)

    used_slugs = set()
    quotes_map = {}
    total_questions = 0
    total_quotes = 0
    quotes_survey_count = 0
    discipline_counts = {}
    panel_counts_by_disc = {}
    all_panel_counts = {}

    for s in data:
        base = slugify(s)
        sl = base
        k = 2
        while sl in used_slugs:
            sl = f'{base}-{k}'
            k += 1
        used_slugs.add(sl)
        s['_slug'] = sl

        disc = s.get('discipline', 'Economics')
        panel = s['panel']
        discipline_counts[disc] = discipline_counts.get(disc, 0) + 1
        all_panel_counts[panel] = all_panel_counts.get(panel, 0) + 1
        panel_counts_by_disc.setdefault(disc, {})
        panel_counts_by_disc[disc][panel] = panel_counts_by_disc[disc].get(panel, 0) + 1

        has_survey_quotes = False
        for q_idx, q in enumerate(s.get('questions', [])):
            total_questions += 1
            if q.get('consensus'):
                q['consensus']['maj'] = compute_maj(q['consensus'])
            if q.get('proviso'):
                q['proviso']['maj'] = compute_proviso_maj(q['proviso'])
            q_list = q.pop('quotes', None) or []
            if len(q_list) > 0:
                q['qc'] = len(q_list)
                quotes_map[f'{sl}-{q_idx}'] = q_list
                total_quotes += len(q_list)
                has_survey_quotes = True
            else:
                q.pop('qc', None)
        if has_survey_quotes:
            quotes_survey_count += 1

    meta = {
        'totalSurveys': len(data),
        'totalQuestions': total_questions,
        'totalQuotes': total_quotes,
        'quotesSurveyCount': quotes_survey_count,
        'distinctPanels': len(all_panel_counts),
        'distinctDisciplines': len(discipline_counts),
        'buildTs': int(datetime.now().timestamp()),
        'disciplineCounts': discipline_counts,
        'allPanelCounts': all_panel_counts,
        'panelCountsByDiscipline': panel_counts_by_disc,
    }
    return data, quotes_map, meta


def safe_inline_json(obj):
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')


def main():
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    core_data, quotes_map, meta = normalize_and_split(data)
    data_json = json.dumps(core_data, separators=(',', ':'), ensure_ascii=False)
    quotes_json = json.dumps(quotes_map, separators=(',', ':'), ensure_ascii=False)
    html = build_html(meta, core_data[:30])

    os.makedirs(OUT_DIR, exist_ok=True)
    json_path = os.path.join(OUT_DIR, 'polls.json')
    quotes_path = os.path.join(OUT_DIR, 'quotes.json')
    html_path = os.path.join(OUT_DIR, 'index.html')

    with open(json_path, 'w', encoding='utf-8') as f:
        f.write(data_json)
    with open(quotes_path, 'w', encoding='utf-8') as f:
        f.write(quotes_json)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)

    print(
        f'Built {html_path} ({len(html)} bytes), {json_path} ({len(data_json)} bytes, '
        f'{len(core_data)} surveys), and {quotes_path} ({len(quotes_json)} bytes, {meta["totalQuotes"]} quotes)'
    )


HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Expert Consensus — Global Expert &amp; Policy Consensus Database</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&display=swap" rel="stylesheet">
<style>
:root {
  --bg: #f7f8fa;
  --surface: #ffffff;
  --surface-subtle: #f1f3f6;
  --ink: #111827;
  --ink-muted: #4b5563;
  --border: #e2e6ec;
  --border-strong: #c8d0db;
  --accent: #1d4e89;
  --accent-hover: #143a68;
  --accent-tint: #eef4fb;

  --sa: #14532d;
  --a: #2b7a4b;
  --u: #b47808;
  --d: #b91c1c;
  --sd: #7f1d1d;
  --no: #9ca3af;

  --text-lg: 1.1875rem;
  --text-base: 0.9375rem;
  --text-sm: 0.8125rem;

  --ease: cubic-bezier(0.22, 1, 0.36, 1);
}

*, *::before, *::after {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

html {
  background: var(--bg);
  color: var(--ink);
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  font-size: 16px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}

body {
  min-height: 100vh;
  background: var(--bg);
  font-variant-numeric: tabular-nums;
}

a {
  color: var(--accent);
  text-decoration: none;
  transition: color 160ms var(--ease);
}

a:hover {
  color: var(--accent-hover);
  text-decoration: underline;
}

/* Single-line editorial masthead */
.masthead {
  position: sticky;
  top: 0;
  z-index: 100;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--border);
}

.masthead-inner {
  max-width: 1120px;
  margin: 0 auto;
  padding: 0.85rem 1.5rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.5rem;
}

.brand {
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: 1.45rem;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--ink);
  white-space: nowrap;
  text-decoration: none;
}

.brand:hover {
  color: var(--ink);
  text-decoration: none;
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 1.75rem;
}

.nav-link {
  background: none;
  border: none;
  padding: 0.35rem 0;
  font-family: 'Inter', sans-serif;
  font-size: var(--text-base);
  font-weight: 500;
  color: var(--ink-muted);
  cursor: pointer;
  position: relative;
  transition: color 160ms var(--ease);
  white-space: nowrap;
}

.nav-link:hover {
  color: var(--ink);
}

.nav-link.active {
  color: var(--ink);
  font-weight: 600;
}

.nav-link.active::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: -0.88rem;
  height: 2px;
  background: var(--accent);
}

.masthead-meta {
  font-size: var(--text-sm);
  color: var(--ink-muted);
  white-space: nowrap;
}

/* Main sheet layout */
.container {
  max-width: 1120px;
  margin: 0 auto;
  padding: 1.5rem 1.5rem 4rem;
}

.page {
  display: none;
}

.page.active {
  display: block;
}

/* Opening header line */
.page-head {
  padding-bottom: 1.25rem;
  border-bottom: 1px solid var(--border);
  margin-bottom: 1.25rem;
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.page-head h1 {
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: clamp(1.65rem, 2.8vw, 2.15rem);
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.15;
  color: var(--ink);
}

.page-head p {
  font-size: var(--text-base);
  color: var(--ink-muted);
  max-width: 68ch;
}

/* Workspace toolbar */
.toolbar {
  display: grid;
  grid-template-columns: minmax(235px, 1.65fr) minmax(160px, 1.05fr) minmax(160px, 1.05fr) minmax(185px, 1.15fr) minmax(120px, 0.72fr);
  gap: 0.65rem;
  align-items: center;
  margin-bottom: 0.9rem;
}

.insights-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.85rem;
  flex-wrap: wrap;
  padding-bottom: 1rem;
  margin-bottom: 1.25rem;
  border-bottom: 1px solid var(--border);
}

.insights-filters {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  flex-wrap: wrap;
}

.insights-summary {
  font-size: var(--text-sm);
  color: var(--ink-muted);
}

.search-wrap {
  position: relative;
}

.search-input {
  width: 100%;
  height: 40px;
  padding: 0 0.9rem;
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  background: var(--surface);
  color: var(--ink);
  font-family: 'Inter', sans-serif;
  font-size: var(--text-base);
  transition: border-color 160ms var(--ease), box-shadow 160ms var(--ease);
}

.search-input::placeholder {
  color: #6b7280;
}

.search-input:focus {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-tint);
}

.ctrl-select {
  height: 40px;
  padding: 0 0.65rem;
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  background: var(--surface);
  color: var(--ink);
  font-family: 'Inter', sans-serif;
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  min-width: 0;
  width: 100%;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  transition: border-color 160ms var(--ease);
}

.insights-filters .ctrl-select {
  width: auto;
  min-width: 210px;
}

.ctrl-select:focus {
  outline: none;
  border-color: var(--accent);
}

.toolbar-sub {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  padding-bottom: 1rem;
  border-bottom: 1px solid var(--border);
  font-size: var(--text-sm);
  color: var(--ink-muted);
}

.toolbar-sub-right {
  display: flex;
  align-items: center;
  gap: 1.25rem;
  flex-wrap: wrap;
}

.check-label {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  cursor: pointer;
  color: var(--ink-muted);
  font-size: var(--text-sm);
  user-select: none;
}

.check-label input {
  width: 15px;
  height: 15px;
  accent-color: var(--accent);
  cursor: pointer;
}

.per-page-inline {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}

.per-page-inline select {
  height: 30px;
  padding: 0 0.45rem;
  border: 1px solid var(--border-strong);
  border-radius: 5px;
  background: var(--surface);
  color: var(--ink);
  font-family: 'Inter', sans-serif;
  font-size: var(--text-sm);
  cursor: pointer;
}

.toolbar-btn {
  height: 30px;
  padding: 0 0.7rem;
  border: 1px solid var(--border-strong);
  border-radius: 5px;
  background: var(--surface);
  color: var(--ink);
  font-family: 'Inter', sans-serif;
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  transition: border-color 160ms var(--ease), background-color 160ms var(--ease), color 160ms var(--ease);
}

.toolbar-btn:hover {
  border-color: var(--accent);
  color: var(--accent);
  background: var(--accent-tint);
}

/* Editorial poll list sheet */
.sheet {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  margin-top: 1.15rem;
}

.poll-row {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 1.3rem 1.55rem;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
  content-visibility: auto;
  contain-intrinsic-size: auto 280px;
  transition: border-color 160ms var(--ease), box-shadow 160ms var(--ease), background-color 160ms var(--ease);
}

.poll-row:hover {
  border-color: var(--border-strong);
  box-shadow: 0 3px 10px rgba(15, 23, 42, 0.06);
}

.poll-row.highlighted {
  background: var(--accent-tint);
  border-color: var(--accent);
}

.poll-row.is-collapsed {
  padding-top: 1.05rem;
  padding-bottom: 1.05rem;
  contain-intrinsic-size: auto 104px;
}

.poll-row.is-collapsed .poll-body {
  display: none;
}

.poll-row.is-collapsed .poll-links {
  margin-bottom: 0;
}

.poll-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.9rem;
  margin-bottom: 0.4rem;
}

.poll-header.is-clickable {
  cursor: pointer;
}

.poll-header-main {
  min-width: 0;
  flex: 1;
}

.card-toggle-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  flex-shrink: 0;
  padding: 0.28rem 0.65rem;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--surface-subtle);
  color: var(--ink-muted);
  font-family: 'Inter', sans-serif;
  font-size: 0.76rem;
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
  transition: border-color 150ms var(--ease), color 150ms var(--ease), background-color 150ms var(--ease);
}

.card-toggle-btn:hover {
  border-color: var(--accent);
  color: var(--accent);
  background: var(--accent-tint);
}

.card-chevron {
  display: inline-block;
  font-size: 0.72rem;
  line-height: 1;
  transition: transform 150ms var(--ease);
}

.poll-row.is-collapsed .card-chevron {
  transform: rotate(-90deg);
}

.poll-body {
  margin-top: 0.15rem;
}

.poll-title {
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: var(--text-lg);
  font-weight: 600;
  line-height: 1.3;
  letter-spacing: -0.01em;
  color: var(--ink);
}

.poll-title a {
  color: var(--ink);
}

.poll-title a:hover {
  color: var(--accent);
  text-decoration: none;
}

.poll-meta {
  font-size: var(--text-sm);
  color: var(--ink-muted);
  line-height: 1.45;
}

.panel-name {
  font-weight: 600;
  color: var(--ink);
}

.poll-links {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  flex-wrap: wrap;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-bottom: 1rem;
}

.poll-links a {
  color: var(--ink-muted);
}

.poll-links a:hover {
  color: var(--accent);
}

.source-pill {
  display: inline-block;
  padding: 0.08rem 0.48rem;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 500;
  line-height: 1.45;
  background: var(--surface-subtle);
  color: var(--ink-muted);
  border: 1px solid var(--border);
}

.source-pill.practitioner {
  background: #fef7e8;
  border-color: #f3dfb0;
  color: #7c5106;
}

.source-pill.clearinghouse {
  background: #eef6f0;
  border-color: #c5e1cd;
  color: #14532d;
}

.source-pill.meta {
  background: #ecfeff;
  border-color: #67e8f9;
  color: #155e75;
  font-weight: 600;
}

.source-pill.shift {
  background: #f5f3ff;
  border-color: #ddd6fe;
  color: #5b21b6;
}

.copy-link-btn {
  background: none;
  border: none;
  padding: 0;
  font-family: 'Inter', sans-serif;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  cursor: pointer;
  transition: color 160ms var(--ease);
}

.copy-link-btn:hover {
  color: var(--accent);
  text-decoration: underline;
}

.question-item {
  padding-top: 1.1rem;
  margin-top: 1.1rem;
  border-top: 1px solid var(--surface-subtle);
}

.question-item:first-of-type {
  padding-top: 0;
  margin-top: 0;
  border-top: none;
}

.q-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.35rem;
  font-size: var(--text-sm);
}

.q-label {
  font-weight: 600;
  color: var(--ink-muted);
}

.verdict {
  font-weight: 600;
  font-size: var(--text-sm);
}

.verdict-strong-agree { color: var(--sa); }
.verdict-agree { color: var(--a); }
.verdict-lean-agree { color: var(--a); }
.verdict-lean-disagree { color: var(--d); }
.verdict-disagree { color: var(--d); }
.verdict-strong-disagree { color: var(--sd); }
.verdict-uncertain { color: var(--u); }
.verdict-mixed { color: var(--ink-muted); }
.verdict-na { color: var(--ink-muted); }
.verdict-categorical { color: var(--accent); }
.verdict-open { color: var(--ink-muted); }

.q-statement {
  font-size: var(--text-base);
  color: var(--ink);
  line-height: 1.55;
  max-width: 78ch;
  margin-bottom: 0.75rem;
  overflow-wrap: anywhere;
}

/* Stacked consensus bar */
.bar-track {
  display: flex;
  height: 24px;
  border-radius: 4px;
  overflow: hidden;
  background: var(--surface-subtle);
  margin-bottom: 0.45rem;
}

.bar-seg {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: var(--text-sm);
  font-weight: 600;
  color: #ffffff;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
}

.bar-seg.sa { background: var(--sa); }
.bar-seg.a { background: var(--a); }
.bar-seg.u { background: var(--u); }
.bar-seg.d { background: var(--d); }
.bar-seg.sd { background: var(--sd); }
.bar-seg.no { background: var(--no); color: #111827; }

.bar-footer {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  font-size: var(--text-sm);
  color: var(--ink-muted);
}

.bar-legend {
  display: flex;
  gap: 0.85rem;
  flex-wrap: wrap;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 2px;
  flex-shrink: 0;
}

.legend-dot.sa { background: var(--sa); }
.legend-dot.a { background: var(--a); }
.legend-dot.u { background: var(--u); }
.legend-dot.d { background: var(--d); }
.legend-dot.sd { background: var(--sd); }
.legend-dot.no { background: var(--no); }

/* Categorical / multi-choice horizontal 0-100% bar chart */
.cat-chart {
  margin: 0.25rem 0 0.5rem;
}

.cat-list {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.cat-row {
  display: flex;
  flex-direction: column;
  gap: 0.22rem;
}

.cat-label {
  font-size: var(--text-sm);
  color: var(--ink);
  font-weight: 500;
  line-height: 1.35;
  overflow-wrap: anywhere;
}

.cat-row.is-top .cat-label {
  font-weight: 600;
}

.cat-bar-line {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.cat-track {
  position: relative;
  flex: 1;
  height: 20px;
  background-color: var(--surface-subtle);
  background-image: linear-gradient(to right, var(--border) 1px, transparent 1px);
  background-size: 25% 100%;
  border-left: 1.5px solid var(--border-strong);
  border-radius: 0 3px 3px 0;
  overflow: hidden;
}

.cat-fill {
  height: 100%;
  border-radius: 0 3px 3px 0;
  background: #64748b;
  transition: width 220ms var(--ease);
}

.cat-row.is-top .cat-fill {
  background: var(--accent);
}

.cat-val {
  min-width: 3.4rem;
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
  flex-shrink: 0;
  text-align: right;
}

.cat-val .cat-count {
  font-weight: 400;
  color: var(--ink-muted);
}

.cat-axis {
  display: flex;
  justify-content: space-between;
  margin-top: 0.3rem;
  padding-right: 4rem;
  font-size: 0.72rem;
  color: var(--ink-muted);
}

/* Single-bar 2-bucket share */
.bar-seg.rest {
  background: #cbd5e1;
  color: #334155;
}

.legend-dot.rest {
  background: #cbd5e1;
}

.open-meta {
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-bottom: 0.25rem;
}

.history-strip {
  margin-top: 0.45rem;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  line-height: 1.45;
}

.history-strip strong {
  color: var(--ink);
  font-weight: 600;
}

/* Unipolar 0-to-max quantity/rating bar chart + Evidence clearinghouse benchmark */
.rating-wrap {
  margin-top: 0.3rem;
}

.rating-scale-labels {
  display: flex;
  justify-content: space-between;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-bottom: 0.35rem;
  gap: 0.5rem;
}

.rating-bar-track {
  position: relative;
  height: 22px;
  background-color: var(--surface-subtle);
  background-image: linear-gradient(to right, var(--border) 1px, transparent 1px);
  background-size: 25% 100%;
  border-left: 1.5px solid var(--border-strong);
  border-radius: 0 4px 4px 0;
}

.rating-bar-fill {
  height: 100%;
  border-radius: 0 4px 4px 0;
  background: var(--accent);
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding-right: 0.45rem;
  color: #ffffff;
  font-size: 0.75rem;
  font-weight: 600;
  white-space: nowrap;
}

.rating-bar-fill.ev-strong-agree { background: var(--sa); }
.rating-bar-fill.ev-agree { background: var(--a); }
.rating-bar-fill.ev-mixed { background: var(--u); }
.rating-bar-fill.ev-disagree { background: var(--d); }

.ev-breakeven {
  position: absolute;
  top: -3px;
  bottom: -3px;
  width: 2px;
  background: rgba(17, 24, 39, 0.38);
  z-index: 3;
}

.rating-bar-callout {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  padding-left: 0.45rem;
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
}

/* Bipolar Likert / spectrum dot-plot */
.rating-dot-stage {
  position: relative;
  height: 44px;
  margin: 0 8px;
  display: flex;
  align-items: flex-end;
  padding-bottom: 10px;
  overflow: visible;
}

.rating-rail {
  position: relative;
  width: 100%;
  height: 6px;
  border-radius: 3px;
  background: var(--surface-subtle);
  border: 1px solid var(--border);
  overflow: visible;
}

.rating-mid-tick {
  position: absolute;
  top: -7px;
  bottom: -7px;
  width: 1.5px;
  background: var(--border-strong);
  transform: translateX(-0.75px);
  z-index: 1;
}

.rating-span {
  position: absolute;
  top: 0;
  bottom: 0;
  border-radius: 3px;
  opacity: 0.42;
  z-index: 2;
}

.rating-span.is-agree { background: var(--a); }
.rating-span.is-disagree { background: var(--d); }
.rating-span.is-mixed { background: var(--u); }
.rating-span.is-neutral { background: var(--accent); }

.rating-dot {
  position: absolute;
  top: 50%;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  transform: translate(-50%, -50%);
  border: 2.5px solid #ffffff;
  box-shadow: 0 0 0 1.5px rgba(17, 24, 39, 0.2);
  z-index: 4;
}

.rating-dot.is-agree { background: var(--a); box-shadow: 0 0 0 1.5px var(--a); }
.rating-dot.is-disagree { background: var(--d); box-shadow: 0 0 0 1.5px var(--d); }
.rating-dot.is-mixed { background: var(--u); box-shadow: 0 0 0 1.5px var(--u); }
.rating-dot.is-neutral { background: var(--accent); box-shadow: 0 0 0 1.5px var(--accent); }

.rating-dot-val {
  position: absolute;
  bottom: 26px;
  transform: translateX(-50%);
  font-size: 0.78rem;
  line-height: 1.1;
  font-weight: 700;
  color: var(--ink);
  background: transparent;
  padding: 0;
  white-space: nowrap;
  z-index: 5;
}

.rating-ticks {
  display: flex;
  justify-content: space-between;
  margin-top: 0.25rem;
  font-size: 0.72rem;
  color: var(--ink-muted);
}

.rating-dot-stage + .rating-ticks {
  margin-left: 8px;
  margin-right: 8px;
}

.rating-breakdown {
  margin-top: 0.45rem;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.35rem 1rem;
  font-size: var(--text-sm);
  color: var(--ink-muted);
}

.rating-breakdown strong {
  color: var(--ink);
  font-weight: 600;
}

/* Qualitative verdict cards & crisp readable evidence summaries */
.ev-verdict-box {
  margin: 0.35rem 0 0.25rem;
  padding: 0.72rem 0.92rem;
  border-radius: 6px;
  border: 1px solid var(--border);
  border-left-width: 3.5px;
  background: var(--surface-subtle);
}

.ev-verdict-box.ev-tone-strong-agree {
  border-left-color: var(--sa);
  background: #f3faf5;
}

.ev-verdict-box.ev-tone-agree {
  border-left-color: var(--a);
  background: #f6fbf7;
}

.ev-verdict-box.ev-tone-disagree {
  border-left-color: var(--d);
  background: #fef6f6;
}

.ev-verdict-box.ev-tone-mixed {
  border-left-color: var(--u);
  background: #fffbeb;
}

.ev-verdict-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem 0.75rem;
  flex-wrap: wrap;
}

.ev-verdict-pill {
  display: inline-block;
  padding: 0.14rem 0.54rem;
  border-radius: 999px;
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.01em;
  color: #ffffff;
  background: var(--accent);
}

.ev-verdict-pill.ev-strong-agree { background: var(--sa); }
.ev-verdict-pill.ev-agree { background: var(--a); }
.ev-verdict-pill.ev-disagree { background: var(--d); }
.ev-verdict-pill.ev-mixed { background: var(--u); }

.ev-verdict-metric {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--ink);
}

.ev-meta-right {
  margin-left: auto;
  font-size: 0.78rem;
  color: var(--ink-muted);
}

.ev-summary-line {
  font-size: 0.88rem;
  color: #1e293b;
  line-height: 1.55;
  max-width: 78ch;
  margin-top: 0.42rem;
}

.rating-group-list {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  margin: 0.35rem 0 0.25rem;
}

.rating-group-row {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.rating-group-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.5rem;
  font-size: var(--text-sm);
}

.rating-group-name {
  font-weight: 600;
  color: var(--ink);
}

.rating-group-val {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: var(--ink);
}

.rating-group-row .rating-dot-stage {
  padding-top: 6px;
  padding-bottom: 6px;
}

.rating-group-row .rating-bar-track {
  height: 20px;
}

.rating-group-list.is-compact {
  gap: 0.28rem;
  margin: 0.45rem 0 0.4rem;
}

.rating-group-list.is-compact .rating-group-row {
  display: grid;
  grid-template-columns: minmax(195px, 265px) minmax(0, 1fr) 74px;
  align-items: center;
  gap: 0.65rem;
  padding: 0.14rem 0;
}

.rating-group-list.is-compact .rating-group-name {
  font-size: 0.82rem;
  font-weight: 500;
  line-height: 1.3;
  color: var(--ink);
  overflow-wrap: anywhere;
}

.rating-group-list.is-compact .rating-bar-track {
  height: 16px;
}

.rating-group-list.is-compact .rating-group-val {
  text-align: right;
  font-size: 0.8rem;
  font-weight: 600;
  white-space: nowrap;
}

/* Meta-analysis mini forest plot */
.meta-wrap {
  margin-top: 0.35rem;
}

.meta-axis-head {
  display: grid;
  grid-template-columns: minmax(195px, 265px) minmax(0, 1fr) 136px;
  gap: 0.65rem;
  align-items: end;
  font-size: 0.72rem;
  color: var(--ink-muted);
  margin-bottom: 0.35rem;
}

.meta-axis-labels {
  display: flex;
  justify-content: space-between;
  gap: 0.5rem;
}

.meta-axis-metric {
  text-align: right;
  font-weight: 600;
  color: var(--ink);
}

.meta-forest-list {
  display: flex;
  flex-direction: column;
  gap: 0.34rem;
}

.meta-forest-row {
  display: grid;
  grid-template-columns: minmax(195px, 265px) minmax(0, 1fr) 136px;
  align-items: center;
  gap: 0.65rem;
  padding: 0.16rem 0;
}

.meta-row-label {
  font-size: 0.82rem;
  font-weight: 500;
  line-height: 1.3;
  color: var(--ink);
  overflow-wrap: anywhere;
}

.meta-track {
  position: relative;
  height: 22px;
  background: var(--surface-subtle);
  border-radius: 4px;
  border: 1px solid var(--border);
}

.meta-null-line {
  position: absolute;
  top: -2px;
  bottom: -2px;
  width: 0;
  border-left: 1.5px dashed #64748b;
  z-index: 1;
}

.meta-whisker {
  position: absolute;
  top: 50%;
  height: 3px;
  transform: translateY(-50%);
  border-radius: 2px;
  z-index: 2;
}

.meta-whisker::before,
.meta-whisker::after {
  content: '';
  position: absolute;
  top: -3.5px;
  width: 1.5px;
  height: 10px;
  background: inherit;
}

.meta-whisker::before { left: 0; }
.meta-whisker::after { right: 0; }

.meta-point {
  position: absolute;
  top: 50%;
  width: 9px;
  height: 9px;
  transform: translate(-50%, -50%) rotate(45deg);
  border: 1.5px solid #ffffff;
  box-shadow: 0 0 0 1px rgba(15, 23, 42, 0.2);
  z-index: 3;
}

.meta-whisker.is-good, .meta-point.is-good { background: var(--a); }
.meta-whisker.is-bad, .meta-point.is-bad { background: var(--d); }
.meta-whisker.is-null, .meta-point.is-null { background: #94a3b8; }
.meta-whisker.is-neutral, .meta-point.is-neutral { background: var(--accent); }

.meta-row-val {
  text-align: right;
  font-size: 0.77rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--ink);
  white-space: nowrap;
}

.meta-row-val.is-null {
  color: var(--ink-muted);
  font-weight: 500;
}

.meta-ticks {
  display: grid;
  grid-template-columns: minmax(195px, 265px) minmax(0, 1fr) 136px;
  gap: 0.65rem;
  margin-top: 0.25rem;
  font-size: 0.7rem;
  color: var(--ink-muted);
}

.meta-ticks-bar {
  position: relative;
  height: 15px;
}

.meta-tick-lbl {
  position: absolute;
  top: 0;
  transform: translateX(-50%);
  white-space: nowrap;
}

.meta-tick-lbl.is-start { transform: none; left: 0 !important; }
.meta-tick-lbl.is-end { transform: translateX(-100%); left: 100% !important; }
.meta-tick-lbl.is-null-lbl { font-weight: 600; color: var(--ink); }

.meta-plain-box {
  margin-top: 0.55rem;
  padding: 0.6rem 0.85rem;
  border-radius: 6px;
  border: 1px solid #cffafe;
  border-left: 3.5px solid #0891b2;
  background: #f0fdfa;
  font-size: 0.86rem;
  color: #1e293b;
  line-height: 1.5;
}

.meta-plain-box strong {
  color: #155e75;
}

.plain-explainer {
  margin-top: 0.48rem;
  padding: 0.5rem 0.78rem;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
  border-left: 3px solid #0891b2;
  background: #f8fafc;
  font-size: 0.83rem;
  color: #1e293b;
  line-height: 1.5;
}

.plain-explainer strong {
  color: #0e7490;
  font-weight: 600;
}

.plain-result {
  margin-top: 0.28rem;
}

.jargon-gloss {
  margin-top: 0.3rem;
  font-size: 0.76rem;
  color: #475569;
  line-height: 1.45;
}

.jargon-gloss strong {
  color: #334155;
  font-weight: 600;
}

body.hide-plain-notes .plain-explainer,
body.hide-plain-notes .meta-plain-box,
body.hide-plain-notes .jargon-gloss {
  display: none;
}

#toggle-plain-notes.is-on {
  border-color: #67e8f9;
  background: #ecfeff;
  color: #155e75;
}

.meta-chips {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.4rem 0.75rem;
  margin-top: 0.45rem;
  font-size: 0.76rem;
  color: var(--ink-muted);
}

.meta-chip-group {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
}

.meta-chip {
  display: inline-block;
  padding: 0.1rem 0.48rem;
  border-radius: 4px;
  background: var(--surface-subtle);
  border: 1px solid var(--border);
  color: var(--ink-muted);
  font-size: 0.72rem;
}

/* Expert quotes disclosure */
.quotes-details {
  margin-top: 0.75rem;
}

.quotes-summary {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--accent);
  cursor: pointer;
  list-style: none;
  user-select: none;
}

.quotes-summary::-webkit-details-marker {
  display: none;
}

.quotes-summary:hover {
  color: var(--accent-hover);
  text-decoration: underline;
}

.quotes-columns {
  margin-top: 0.7rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--border);
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.25rem;
}

.quote-col-head {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--ink);
  margin-bottom: 0.5rem;
}

.quote-entry {
  padding-left: 0.85rem;
  border-left: 2px solid var(--border-strong);
  margin-bottom: 0.75rem;
}

.quote-entry:last-child {
  margin-bottom: 0;
}

.quote-entry.agree-side { border-left-color: var(--a); }
.quote-entry.other-side { border-left-color: var(--d); }
.quote-entry.uncertain-side { border-left-color: var(--u); }
.quote-entry.neutral-side { border-left-color: var(--accent); }

.quote-text {
  font-size: var(--text-base);
  color: var(--ink);
  line-height: 1.5;
  margin-bottom: 0.25rem;
  overflow-wrap: anywhere;
}

.quote-attr {
  font-size: var(--text-sm);
  color: var(--ink-muted);
}

.show-all-quotes-btn {
  margin-top: 0.65rem;
  background: none;
  border: none;
  padding: 0;
  font-family: 'Inter', sans-serif;
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--accent);
  cursor: pointer;
}

.show-all-quotes-btn:hover {
  color: var(--accent-hover);
  text-decoration: underline;
}

/* Primary action button */
.primary-btn {
  display: block;
  margin: 1.5rem auto 0;
  padding: 0.7rem 1.75rem;
  background: var(--accent);
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-family: 'Inter', sans-serif;
  font-size: var(--text-base);
  font-weight: 600;
  cursor: pointer;
  transition: background-color 160ms var(--ease);
}

.primary-btn:hover {
  background: var(--accent-hover);
}

/* Insights sections */
.section-block {
  margin-top: 2.25rem;
}

.section-block:first-child {
  margin-top: 0;
}

.section-heading {
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: 1.45rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--ink);
  margin-bottom: 0.3rem;
}

.section-desc {
  font-size: var(--text-base);
  color: var(--ink-muted);
  margin-bottom: 1rem;
  max-width: 65ch;
}

.metrics-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  overflow: hidden;
  margin-bottom: 1.25rem;
}

.metric-cell {
  padding: 1.1rem 1.25rem;
  border-right: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

.metric-num {
  font-family: 'Source Serif 4', Georgia, serif;
  font-size: 1.75rem;
  font-weight: 700;
  line-height: 1.15;
  color: var(--ink);
}

.metric-lbl {
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-top: 0.2rem;
}

.methodology {
  padding: 1rem 1.25rem;
  background: var(--surface-subtle);
  border-left: 3px solid var(--accent);
  border-radius: 0 6px 6px 0;
  font-size: var(--text-sm);
  color: var(--ink-muted);
  margin-bottom: 1.5rem;
}

.methodology strong {
  color: var(--ink);
}

.empty-state {
  padding: 2.5rem 1.5rem;
  text-align: center;
  color: var(--ink-muted);
  font-size: var(--text-base);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
}

@media (max-width: 980px) {
  .toolbar {
    grid-template-columns: 1fr 1fr;
  }
  .search-wrap {
    grid-column: 1 / -1;
  }
  .masthead-meta {
    display: none;
  }
}

@media (max-width: 760px) {
  .metrics-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .masthead-inner {
    padding: 0.7rem 1rem 0.65rem;
    flex-direction: column;
    align-items: flex-start;
    gap: 0.45rem;
  }
  .brand {
    font-size: 1.2rem;
  }
  .nav-links {
    gap: 1.25rem;
    width: 100%;
  }
  .nav-link.active::after {
    bottom: -0.68rem;
  }
  .container {
    padding: 1rem 1rem 3rem;
  }
  .toolbar {
    grid-template-columns: 1fr;
  }
  .insights-filters .ctrl-select {
    width: 100%;
  }
  .poll-row {
    padding: 1.2rem 1rem;
  }
  .poll-header {
    flex-direction: column;
    gap: 0.5rem;
  }
  .rating-group-list.is-compact .rating-group-row {
    grid-template-columns: 1fr auto;
    gap: 0.2rem 0.5rem;
    padding: 0.25rem 0;
  }
  .rating-group-list.is-compact .rating-bar-track {
    grid-column: 1 / -1;
    height: 14px;
  }
  .rating-group-list.is-compact .rating-dot-stage {
    grid-column: 1 / -1;
  }
  .meta-axis-head, .meta-ticks {
    display: none;
  }
  .meta-forest-row {
    grid-template-columns: 1fr auto;
    gap: 0.2rem 0.5rem;
    padding: 0.25rem 0;
  }
  .meta-track {
    grid-column: 1 / -1;
    height: 18px;
  }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    transition: none !important;
    animation: none !important;
  }
}
</style>
</head>
<body>

<header class="masthead">
  <div class="masthead-inner">
    <a href="#top" class="brand" id="brand-home">Expert Consensus</a>
    <nav class="nav-links" aria-label="Primary">
      <button type="button" class="nav-link active" data-page="polls">Archive</button>
      <button type="button" class="nav-link" data-page="insights">Insights</button>
    </nav>
    <div class="masthead-meta" id="masthead-meta">Loading archive…</div>
  </div>
</header>

<main class="container" id="top">
  <!-- POLLS WORKSPACE -->
  <section class="page active" id="page-polls">
    <div class="page-head">
      <h1>Global expert consensus &amp; meta-analysis archive</h1>
      <p>Searchable archive of vetted academic panels, practitioner surveys, empirical policy clearinghouses, and landmark meta-analyses spanning philosophy, physics &amp; natural sciences, economics, history, business &amp; finance, political science, public policy, law, psychology, sociology, education, biology, medicine, computer science, and energy.</p>
    </div>

    <div class="toolbar">
      <div class="search-wrap">
        <input type="search" class="search-input" id="search" aria-label="Search archive" placeholder="Search topics, claims, or sources">
      </div>
      <select class="ctrl-select" id="discipline-select" aria-label="Filter by discipline">
        <option value="all">All disciplines</option>
      </select>
      <select class="ctrl-select" id="panel-select" aria-label="Filter by panel">
        <option value="all">All panels</option>
      </select>
      <select class="ctrl-select" id="consensus-select" aria-label="Filter by consensus or format">
        <option value="all">Any format or consensus</option>
        <option value="agree">Agreement</option>
        <option value="disagree">Disagreement</option>
        <option value="mixed">Uncertain or mixed</option>
        <option value="nonlikert">Multi-choice or scale</option>
        <option value="meta">Meta-analyses</option>
        <option value="evidence">Empirical clearinghouses</option>
        <option value="practitioner">Practitioner surveys</option>
        <option value="reversal">Consensus shifts &amp; reversals</option>
      </select>
      <select class="ctrl-select" id="sort-select" aria-label="Sort entries">
        <option value="newest">Newest first</option>
        <option value="oldest">Oldest first</option>
        <option value="random">Shuffle</option>
      </select>
    </div>

    <div class="toolbar-sub">
      <div id="result-count">Loading archive…</div>
      <div class="toolbar-sub-right">
        <button type="button" class="toolbar-btn is-on" id="toggle-plain-notes" aria-pressed="true" title="Show or hide plain-English explanations (ASD-STE100 style)">Plain English: On</button>
        <button type="button" class="toolbar-btn" id="toggle-all-cards">Collapse all</button>
        <label class="check-label">
          <input type="checkbox" id="quotes-only">
          <span>With expert quotes</span>
        </label>
        <div class="per-page-inline">
          <label for="per-page">Show</label>
          <select id="per-page">
            <option value="15">15</option>
            <option value="30" selected>30</option>
            <option value="60">60</option>
            <option value="9999">All</option>
          </select>
        </div>
      </div>
    </div>

    <div class="sheet" id="grid"></div>
    <button type="button" class="primary-btn" id="load-more" style="display:none">Load more entries</button>
  </section>

  <!-- INSIGHTS -->
  <section class="page" id="page-insights">
    <div class="page-head">
      <h1>Consensus insights</h1>
      <p>Where vetted scholars, scientists, clinicians, and judges agree most strongly, disagree most sharply, and remain divided.</p>
    </div>
    <div class="insights-toolbar">
      <div class="insights-filters">
        <select class="ctrl-select" id="insights-discipline" aria-label="Filter insights by discipline">
          <option value="all">All disciplines</option>
        </select>
        <select class="ctrl-select" id="insights-panel" aria-label="Filter insights by panel">
          <option value="all">All panels</option>
        </select>
      </div>
      <div class="insights-summary" id="insights-filter-summary"></div>
    </div>
    <div id="insights-content"></div>
  </section>

  <footer style="margin-top:3rem;padding-top:1.25rem;border-top:1px solid var(--border);font-size:var(--text-sm);color:var(--ink-muted);display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.75rem;">
    <span>An independent, non-commercial student project built for quick access to vetted expert opinions and landmark meta-analyses. Not affiliated with any listed panel or institution; all data links back to its original authors and sources. Plain-English explanations follow <a href="https://github.com/harry-sandhu/ASD-STE100" target="_blank" rel="noopener">ASD-STE100</a> principles.</span>
    <a href="https://github.com/jeddyng/expert-consensus" target="_blank" rel="noopener">GitHub repository</a>
  </footer>
</main>

<script>
window.__ARCHIVE_META__ = __ARCHIVE_META_JSON__;
window.__INITIAL_POLLS__ = __INITIAL_POLLS_JSON__;
</script>
<script>
let DATA = Array.isArray(window.__INITIAL_POLLS__) ? window.__INITIAL_POLLS__ : [];
const ARCHIVE_META = window.__ARCHIVE_META__ || null;
const ASSET_V = (ARCHIVE_META && ARCHIVE_META.buildTs) ? ('?v=' + ARCHIVE_META.buildTs) : '';
let dataLoaded = DATA.length > 0;
let fullDataLoaded = false;
let userInteracted = false;

let QUOTES_MAP = null;
let quotesPromise = null;

const DISCIPLINE_ORDER = [
  'Economics',
  'Business, Finance & Accounting',
  'Political Science & IR',
  'Public Policy & Governance',
  'Law & Legal Theory',
  'Philosophy',
  'Physics & Natural Sciences',
  'Sociology, Criminology & Anthropology',
  'Psychology & Behavioral Science',
  'Higher Education & Media',
  'Biology, Neuroscience & Bioethics',
  'Medicine, Health & Nutrition',
  'Mathematics & Computer Science',
  'Engineering, Energy & Climate Policy',
];

const PANEL_LABELS = {
  'US': 'US (Clark Center)',
  'Europe': 'Europe (Clark Center)',
  'Finance': 'Finance (Clark Center)',
  'FT-Booth Macro': 'FT-Booth Policy (US Macro)',
  'AEA Survey': 'AEA Policy Surveys (1990–2021)',
  'US Labor & Public Econ': 'US Labor & Public Econ (Fuchs et al.)',
  'Social Discounting Survey': 'Social Discounting (Drupp et al.)',
  'Cross-National Economists (1984 AER)': '5-Nation Economists (Frey et al. 1984 AER)',
  'Environmental & Resource Economists': 'Environmental & Resource Econ (UNL)',
  'UK': 'UK (CfM–NIESR)',
  'Germany': 'Germany (ifo–F.A.Z. Ökonomenpanel)',
  'Switzerland': 'Switzerland (KOF–NZZ ETH Zurich)',
  'Australia': 'Australia (ESA National Panel)',
  'New Zealand': 'New Zealand (NZEES)',
  'Czech Economists': 'Czechia (Šťastný CEA Survey)',
  'European Economic Panel (PEI & IfW Kiel)': 'EU Policy (European Economic Panel — PEI & IfW Kiel)',
  'Global Economists (19-Country Survey)': '19-Country Economists (Javdani & Chang)',
  'CEO Pay Survey (Edmans, Gosling & Jenter)': 'CEO Pay Design (Edmans, Gosling & Jenter)',
  'Corporate Financial Executives (Graham et al.)': 'Corporate CFO & Financial Exec Surveys (Graham, Harvey et al.)',
  'Valuation Specialists (Mukhlynina & Nyborg)': 'Valuation Practitioners (Mukhlynina & Nyborg)',
  'CFA Institute': 'CFA Institute Global Member Surveys',
  'SMU Fair Value Survey': 'Fair Value vs. Historical Cost (SMU / ISCA / IVAS)',
  'Accounting Faculty (KPMG–AAA)': 'US Accounting Faculty on IFRS vs. GAAP (KPMG–AAA)',
  'Foreign Affairs': 'Foreign Affairs (Ask the Experts)',
  'Bright Line Watch': 'Bright Line Watch (US PoliSci)',
  'TRIP IR Panel': 'TRIP IR Scholars (William & Mary)',
  'Middle East Scholar Barometer': 'Middle East Scholar Barometer (UMD/POMEPS)',
  'CivicPulse Local Policymakers': 'US Local Policymakers (CivicPulse)',
  'US Police Officers (Pew)': 'US Police Officers (Pew Research)',
  'Policy Impacts Library': 'Policy Impacts Library (Hendren & Sprung-Keyser MVPF)',
  'WSIPP Benefit-Cost': 'WSIPP Benefit-Cost Clearinghouse (Meta-Analyses)',
  'US Law Professors': 'US Law Professors (Martinez & Tobia)',
  'BLW Legal Panel': 'Law Professors & Judges (BLW)',
  'Global Law Professors': 'Global Law Professors (Martínez & Winter)',
  'PhilPapers Survey': 'PhilPapers 2020 Survey (Bourget & Chalmers)',
  'APS / Physics Magazine': 'Big Mysteries Survey (Afshordi, Halper, Rini & Schirber)',
  'Nature Quantum Survey': 'Nature Quantum Centenary Survey (Gibney 2025)',
  'ASA Sociologists': 'ASA Sociological Theorists (Horowitz et al. 2014)',
  'US University Sociologists': 'US University Sociologists (Horowitz et al. 2018)',
  'US Anthropologists': 'US Graduate Anthropologists (Horowitz et al. 2019)',
  'US Anthropologists (Race & Genetics)': 'US Anthropologists on Race (Wagner et al. 2017)',
  'Sociology of Religion Scholars': 'Sociology of Religion Scholars',
  'Leading Criminologists': 'Leading Criminologists (Radelet & Lacock)',
  'IUSSP Global Demographers': 'IUSSP Global Demographers (Van Dalen & Henkens)',
  'Eyewitness Psychology': 'Eyewitness Memory Scientists (Kassin / Seale-Carlisle)',
  'Teen Digital Tech Panel': 'Teen Digital Tech Delphi (Capraro et al.)',
  'Intelligence Research': 'Intelligence Research (Rindermann / Reeve)',
  'Personality Disorder Experts': 'Personality Disorder Experts (Morey & Hopwood)',
  'Memory Science vs. Clinicians': 'Memory Scientists vs. Clinicians (Patihis et al.)',
  'APA Psychologists (Parenting Policy)': 'APA Psychologists on Spanking (Miller-Perrin & Rush)',
  'Practicing Psychologists (DSM-5)': 'Psychologists on DSM-5 (Raskin et al.)',
  'US University Faculty (FIRE)': 'US University Faculty (FIRE National Surveys)',
  'US Faculty on AI (AAC&U / Elon)': 'US Faculty on GenAI (AAC&U / Elon)',
  'Global Journalists (WJS)': 'Global Journalists (Worlds of Journalism)',
  'Global Neuroscientists': 'Global Neuroscientists (PNAS / PLOS)',
  'US Bioethicists (VIBeS)': 'US Bioethicists (VIBeS Survey)',
  'Human Genetics & Gene Editing': 'Clinical Genetics & CRISPR Societies',
  'Invasion & Conservation Biology': 'Invasion & Conservation Biologists',
  'Conservation Evidence (University of Cambridge)': 'Conservation Evidence (University of Cambridge)',
  'Animal Behavior & Consciousness Researchers': 'Animal Behavior & Consciousness Scientists (Zipple et al.)',
  'US Physicians (JAMA Cost Control)': 'US Physicians on Cost Control (Tilburt et al. JAMA)',
  'Global Physicians (17-Country Survey)': 'Global Physicians on Assisted Dying (17 Countries)',
  'Medscape Physician Ethics': 'US Physicians Ethics Report (Medscape)',
  'NEJM Catalyst Insights Council': 'NEJM Catalyst Insights Council (Clinicians & Leaders)',
  'Dietary Protein Workshop': 'Dietary Protein Needs Workshop (Kanter et al.)',
  'Sleep Medicine Experts': 'Sleep Medicine Experts (Robbins et al.)',
  'Stretching Consensus Panel (Warneke et al.)': 'International Stretching Delphi Consensus (Warneke et al.)',
  'ADA Clinical Evaluators (ACE)': 'US Dentists (ADA Clinical Evaluators Panel)',
  'Dental Practitioners (SDF / Amalgam)': 'Dental Practitioners (SDF & Amalgam)',
  'AAAS Scientists': 'AAAS Scientists (Pew Research)',
  'Harvard HICRC Firearms': 'Firearm Researchers (Harvard HICRC)',
  'Theoretical CS & Math (SIGACT)': 'Theoretical CS & Math (Gasarch SIGACT)',
  'Research Mathematicians (EMS)': 'Research Mathematicians (EMS Worldwide)',
  'ML Researchers (NeurIPS/ICML)': 'ML Researchers (NeurIPS / ICML)',
  'Software Engineering Research': 'Software Engineering (Devanbu et al. ICSE)',
  'Cybersecurity Experts (Google/SOUPS)': 'Cybersecurity Experts (USENIX SOUPS Trilogy)',
  'US AI Experts (Pew Research)': 'US AI Experts (Pew Research Center)',
  'Stack Overflow Developer Survey': 'Stack Overflow Global Developer Survey',
  'IEEE Power & Energy Society': 'Power & Electrical Engineers (IEEE PES Global)',
  'Climate Policy Researchers': 'Climate Policy Instrument Scientists (Drews et al.)',
  'OECD Paris Agreement Experts': 'Climate Policy Experts & Officials (OECD)',
  'Autonomous Vehicle Specialists': 'Autonomous Vehicle Specialists (Driverless Futures)',
  'U.S. District Judges (USSC)': 'US District Judges (US Sentencing Commission)',
  'Federal Judges (FJC Evidence Rules)': 'Federal District Judges (FJC Rule 801(d)(1)(B))',
  'Congressional Drafters (Gluck & Bressman)': 'Congressional Drafters (Gluck & Bressman)',
  'Software IP Attorneys vs. Developers': 'IP Attorneys vs. Software Developers (Oz 1998)',
  'Bain Management Tools & Trends': 'Global Executives (Bain Management Tools)',
  'Danish Surgeons (Appendicitis)': 'Danish Surgeons (National Appendicitis Survey)',
  'US Physicians (Overtreatment)': 'US Physicians on Overtreatment (Lyu et al.)',
  'Italian Public Health Professionals': 'Public Health Professionals (Italian Vaccination Survey)',
  'California Dentists (Sugar & Policy)': 'California Dentists on Sugar & Policy (JDR)',
  'Norwegian Veterinarians (Assisted Dying)': 'Norwegian Veterinarians (Human Assisted Dying)',
  'Infrastructure Sustainability Engineers': 'Infrastructure Engineers & PMs (Sustainable Construction)',
  'US Immigration Experts (Hoover)': 'US Immigration Experts (Hoover Institution)',
  'Antitrust Economists (ABA Task Force)': 'Antitrust Economists (ABA Economic Evidence Task Force)',
  'Emotion Scientists (Ekman Survey)': 'Emotion Scientists (Ekman 2016 Survey)',
  'Academic Dermatologists (JAAD Delphi)': 'Cosmetic Dermatologists (JAAD / Egyptian RAND-UCLA)',
  'US Pediatricians (Spanking & Fever)': 'Pediatricians on Spanking & Fever Management',
  'Geriatric Deprescribing Panel': 'Geriatric Deprescribing & Medication Priorities',
  'Orthopedic & Surgical Panels': 'Orthopedic & Surgical Specialists (RCTs & Bone Health)',
  'Agronomy & Soil Science Experts': 'Regenerative Agronomy & Root-Crop Specialists',
  'Clinical Trial Statisticians (Hemming et al.)': 'Clinical Trial Statisticians (Hemming et al. 2024)',
  'Elite S&C Coaches (Luders Delphi)': 'Elite S&C Coaches (Complex Contrast Training Delphi)',
  'Cardiologists (Singapore ACS Consensus)': 'Cardiologists (Singapore Post-ACS Lipid Consensus)',
  'Plant Scientists (Plant Intelligence Survey)': 'Plant Scientists (Plant Intelligence Survey)',
  'Finland (Ekonomistikone)': 'Finland (Ekonomistikone Economists Panel)',
  'Netherlands (Me Judice)': 'Netherlands (Me Judice Economenpanel)',
  'France (TSE / Wasmer-Mayer)': 'France (TSE / AFSE Academic Economists)',
  'Sweden (IFN Social Scientists)': 'Sweden (IFN Social Scientists Across 7 Disciplines)',
  'Consciousness Scientists (ASSC)': 'Consciousness Scientists (ASSC Francken et al.)',
  'Gun Policy Experts (RAND)': 'Gun Policy Experts (RAND Restrictive vs. Permissive)',
  'Corporate Directors (ECGI)': 'Global Corporate Directors (Licht & Adams ECGI)',
  'AI Researchers (AI Impacts ESPAI)': 'AI Researchers (AI Impacts ESPAI 2023–2026)',
  'IPCC Climate Scientists (Guardian)': 'IPCC Climate Scientists (2024 Global Survey)',
  'USPSTF Clinical Evidence': 'USPSTF Clinical Preventive Services Evidence',
  'EEF Teaching & Learning Toolkit': 'EEF Teaching & Learning Toolkit (K–12 Meta-Analyses)',
  'Social Programs That Work': 'Social Programs That Work (RCT Clearinghouse)',
  'NIJ CrimeSolutions': 'NIJ CrimeSolutions (Justice Evidence Clearinghouse)',
  'CDC Community Guide (CPSTF)': 'CDC The Community Guide (CPSTF Systematic Reviews)',
  'Growth vs. Environment Scientists': 'Growth vs. Environment Scientists (Drews & van den Bergh 2017)',
  'Economics Observatory (Clark vs. Public)': 'Economics Observatory (Clark Center vs. Public)',
  'CSIS ChinaPower Expert Survey': 'CSIS ChinaPower (China, Taiwan & US Policy Experts)',
  'NYU Policy Integrity Climate Economists': 'NYU Policy Integrity (PhD Climate Economists)',
  'Uruguay Economists Survey (UdelaR)': 'Uruguay Economists Survey (Amarante et al. 2023)',
  'NABE Economic Policy Survey': 'NABE Economic Policy Survey (2026)',
  'GovAI Safety & Governance Survey': 'Centre for the Governance of AI (GovAI Best Practices)',
  'HKS Misinformation Experts': 'Harvard Kennedy School Misinformation Review',
  'Chatham House / UNEP Plastics Delphi': 'Chatham House / UNEP INC-3 Chemicals & Plastics Delphi',
  'AI Reliability & Security Research Delphi': 'AI Reliability & Security Research Priorities Delphi',
  'RAND Back Pain Appropriateness Panel': 'RAND/UCLA Spinal Manipulation Appropriateness Panel',
  'NBER SNAP Nutrition Experts': 'NBER SNAP Nutrition & Behavioral Economics Survey',
  'Drug Harms MCDA Panels': 'Drug Harms MCDA Panels (Canada 2026)',
  'Food Science & Nutrition Delphis': 'Food Science, UPF & Scientific Integrity Delphis',
  'Society of Toxicology (GMU CMPA)': 'Society of Toxicology Survey (GMU CMPA)',
  'Defense Priorities Taiwan Survey': 'Defense Priorities Taiwan Security Expert Survey',
  'Sports Science Position Stands (ISSN / IUSCA)': 'Sports Science Position Stands (ISSN & IUSCA)',
  'Strength & Hypertrophy Expert Panels': 'Strength, Conditioning & Warm-Up Expert Panels',
  'Sports Medicine & Concussion Panels': 'Sports Medicine & Concussion Consensus Panels (IOC & Amsterdam)',
  'Choosing Wisely Canada': 'Choosing Wisely Canada (Specialty Recommendations)',
  'NICE Do Not Do Recommendations': 'NICE (UK) Clinical "Do Not Do" Recommendations',
  'Medical Reversals Clearinghouse (eLife / BMJ)': 'Medical Reversals Clearinghouse (eLife & BMJ Open)',
  'National Sleep Foundation Panel': 'National Sleep Foundation Sleep Duration Consensus',
  'Biomarkers of Aging Delphi': 'Biomarkers of Aging Consensus Delphi',
  'Vaping & Tobacco Cessation Delphi': 'Swiss E-Cigarette Regulation & Cessation Delphi',
  'Clinical Psychiatry Delphis': 'Clinical Psychiatry Delphis (APAC Anhedonia & DMDD)',
  'Childhood Fluoride Consensus Panel': 'Childhood Fluoride Programs Consensus Panel',
  'Worlds of Journalism Study (WJS3)': 'Worlds of Journalism Study (Wave 3: 75 Countries)',
  'Pew Research Journalists Survey': 'Pew Research Center U.S. Journalists vs. Public Survey',
  'The American Journalist Study': 'The American Journalist Study (2022)',
  'World Federation of Science Journalists (WFSJ)': 'WFSJ Global Science Journalism Ethics Survey',
  'CNTI Global Journalists AI Survey': 'CNTI Global Journalists, Technology & AI Survey',
  'Media Insight Project (API / AP-NORC)': 'Media Insight Project (API / AP-NORC) Journalists vs. Public',
  'IFCN / Poynter Fact-Checkers': 'IFCN / Poynter State of the Fact-Checkers (2025/2026)',
  'Happiness Research (Delphi)': 'Ways to Greater Happiness (Veenhoven Delphi)',
  'Well-Being & Income Research': 'Well-Being & Income Research (Killingsworth/Kahneman/Folk & Dunn)',
  'Political Polarization Intervention Mega-Study': 'Strengthening Democracy Challenge (Science 2024)',
  'I/O Psychology (Sackett & Selection Panels)': 'I/O Psychology Selection Validity (Sackett et al. 2022)',
  'Loneliness & Social Isolation Delphi': 'Loneliness Interventions Meta-Analysis (Masi et al. 2011)',
  'Gender-Affirming & Pediatric Clinicians': 'Pediatricians, WPATH SOC-8 & ICD-11 Gender Care',
  'Astrobiology Consensus Panel': 'Astrobiologists Consensus (Vickers et al. 2025)',
  'Academic Biologists (Life Beginning Survey)': 'Academic Biologists on Human Life Beginning (Jacobs)',
  'Austrian Economists (Frey et al.)': 'Austrian Economists Doctrinal Survey (Frey et al. Empirica)',
  'Elite Scientists Religion Survey (NAS)': 'U.S. NAS Elite Scientists on God & Immortality (1914–1998)',
  'Metascience & Reproducibility Surveys': 'Nature 2016 & Biomedical Reproducibility Surveys',
  'Forensic Science Validity (PCAST & Jurors)': 'PCAST 2016 Forensic Science Validity & Juror Calibration',
  'Cornell Health Policy Insight Panel': 'Cornell Health Policy Insight Panel (2026)',
  'Venezuela Economists Panel (Prodavinci)': 'Prodavinci Venezuela Economists Panel',
  'Turkish Economists (Çevik & Umutlu)': 'Turkish University Economists (Çevik & Umutlu Dec 2024)',
  'Mexican Economists (Andere et al.)': 'Mexican Academic Economists (Andere et al. 2020)',
  'ITIF / GTIPA Think Tanks': 'ITIF / GTIPA Global Think Tanks (Sept 2026)',
  'Council on Foreign Relations (Pew / CFR)': 'Pew & Council on Foreign Relations Survey (2013)',
  'U.S. Sworn Police Officers (Pew Research)': 'Pew Behind the Badge: Sworn Police Officers vs. Public',
  'U.S. K–12 Teachers (Pew Research)': 'Pew Research U.S. Public K–12 Teachers (2024)',
  'U.S. Military Veterans (Pew Research)': 'Pew Research U.S. Military Veterans (2019)',
  'INET International Economists': 'INET International Economists on Pew Propositions (2025)',
  'U.S. College Provosts (Gallup / IHE)': 'Gallup & Inside Higher Ed Provosts Survey (2019)',
  'Private Equity & Venture Capital Investors (Gompers et al.)': 'PE & VC Decision-Making Surveys (Gompers, Kaplan et al.)',
  'Institutional Investors (Governance & Climate)': 'Institutional Investors: Governance, Activism & Climate Risk',
  'Asset Pricing Investor Field Tests (Choi et al.)': 'Asset Pricing Field Tests (Millionaires & Retail Investors)',
  'Investment Banking Fairness & M&A Audits': 'SEC Fairness Opinions & M&A Advisory Empirical Audits',
  'Investment Bankers & IPO Practitioners': 'Investment Bankers, Financial Advisors & IPO Executives',
  'European & Global Valuation Practitioners': 'European & Global Corporate Valuation Practitioners',
  'Buy-Side & Sell-Side Equity Analysts': 'Buy-Side & Sell-Side Equity Analysts (Brown et al.)',
  'SESP Social Psychologists': 'SESP Social Psychologists (Buss & von Hippel)',
  'American Meteorological Society (AMS)': 'American Meteorological Society (AMS) Members',
  'WMO Tropical Cyclone Specialists': 'WMO Tropical Cyclone Specialists (Knutson et al.)',
  'ICS Stratigraphy & Anthropocene Panels': 'ICS Stratigraphy & Anthropocene Formal Votes',
  'Urban Planning & Walkability Delphis': 'Urban Planning & Walkability Expert Delphis',
  'IAU General Assembly Astronomers': 'IAU 2006 General Assembly Astronomers',
  'SETI / METI Governance Survey': 'SETI & Active Messaging (METI) Governance Survey',
  'Cosmology & Astrophysics Evidence Audits': 'Cosmology & Astrophysics Statistical Audits',
  'Macroeconomic Meta-Analyses': 'Macroeconomic Meta-Analyses (Debt & Growth)',
  'Fiscal Opinion & Political Experiments': 'Cross-National Fiscal Opinion Experiments',
  'Political Psychology Meta-Analyses': 'Political Psychology Ideological Bias Meta-Analyses',
  'Cross-Cultural Values & Morality Audits': 'Cross-Cultural Values & Universal Morality Audits',
  'Habit Formation Behavioral Science': 'Habit Formation Behavioral Science Audits',
  'NLP Community Metasurvey (ACL)': 'NLP Community Metasurvey (Michael et al. 2022)',
  'AI Alignment & Sycophancy Experts': 'AI Sycophancy & Alignment Experts (Ye et al. 2026)',
  'Frontier AI R&D Researchers': 'Frontier AI R&D Researchers (Field et al. 2026)',
  'Quantum Foundations Physicists': 'Quantum Foundations Physicists (SKZ / Bielefeld / Aarhus)',
  'Particle & Cosmology Vacuum Panel': 'Vacuum Metastability Panel (Stone et al. 2025)',
  'Biogerontology & Aging Scientists': 'Biogerontology & Aging Scientists (Gladyshev / Cohen)',
  'C-SCOPE Scientific Consensus Pilot': 'C-SCOPE Scientific Consensus Pilot (Vickers et al. 2024)',
  'US Economics Professors (Klein et al.)': 'US Economics Professors (Klein, Davis & Hedengren 2013)',
  'SAEE Economists vs. Public (Kaiser / Caplan)': 'SAEE Economists vs. Public (Caplan 2002)',
  'Sapienza & Zingales (IGM vs. Public)': 'Sapienza & Zingales (IGM Experts vs. US Public 2013)',
  'Presidential Historians (C-SPAN)': 'Presidential Historians (C-SPAN Surveys)',
  'Sociology & Social Science Many-Analysts': 'Many-Analysts Social Science (Breznau et al.)',
  'Biophysics & Bioimaging Consortia (MISEV / ITRUSST)': 'Biophysics & Bioimaging Consortia (MISEV / ITRUSST)',
  'European Cardiologists (EHRA / ESC)': 'European Cardiologists (EHRA / ESC)',
  'Running & Endurance Science Panels': 'Running & Endurance Science Panels',
  'Clinical & Medical Nutrition Delphis': 'Clinical & Medical Nutrition Delphis',
  'Linguistics & Language Science (Grambank / CATALISE)': 'Linguistics & Language Science (Grambank / CATALISE)',
  'Zoo Keepers & Captive Wildlife Staff': 'Zoo Keepers & Captive Wildlife Staff',
  'Wildlife Biologists & Zoology Policy Panels': 'Wildlife Biologists & Zoology Policy Panels',
  'Earth Scientists & Geologists': 'Earth Scientists & Geologists',
  'Global Bond Issuers (Green & Sovereign)': 'Global Bond Issuers (Green & Sovereign)',
  'Global Public Health Experts (Nature Delphi)': 'Global Public Health Experts (Nature Delphi)',
  'Neonatology & Infant Care Consensus Panels': 'Neonatology & Infant Care Consensus Panels',
  'Animal Welfare & Veterinary Ethics Panels': 'Animal Welfare & Veterinary Ethics Panels',
  'American Economic Historians (Whaples 1995)': 'American Economic Historians (Whaples 1995 JEH)',
  'IGM Consensus & Polarization Audit (Gordon & Dahl)': 'IGM Consensus Audit (Gordon & Dahl 2013 NBER)',
  'Clinical & Medical Meta-Analyses': 'Clinical & Medical Meta-Analyses (Lancet / BMJ / Cochrane)',
  'Nutrition & Lifestyle Meta-Analyses': 'Nutrition & Lifestyle Meta-Analyses (BMJ / JAMA / JAHA)',
  'Sports & Exercise Meta-Analyses': 'Sports & Exercise Meta-Analyses (BJSM)',
  'Psychiatry & Behavioral Meta-Analyses': 'Psychiatry & Behavioral Meta-Analyses (JAMA / JFP)',
  'Criminology & Policing Meta-Analyses (Campbell)': 'Criminology & Policing Meta-Analyses (Campbell Reviews)',
  'Climate & Energy Policy Meta-Analyses': 'Climate & Energy Policy Meta-Analyses (Nature Comms)',
  'Replicability & Metascience Audits': 'Replicability & Metascience Audits (Science / Nat. Hum. Behav.)',
  'Global Philosophers on Moral Expertise': 'Global Philosophers on Moral Expertise (Niv & Sulitzeanu-Kenan 2022)',
  'Ethics Professors vs. Non-Ethicist Academics (Schwitzgebel & Rust)': 'Ethics Professors vs. Other Academics (Schwitzgebel & Rust 2014)',
  'AAAI AI Researchers (2025 Presidential Panel)': 'AAAI 2025 Presidential Panel Community Survey (N = 475)',
  'AI Existential Risk Survey (Field 2025)': 'AI Existential Risk & P(doom) Survey (Field 2025, N = 111)',
  'Global Wind Energy Experts (LBNL / IEA Wind)': 'Global Wind Energy Experts (Wiser et al. Nature Energy 2021)',
  'Carbon Dioxide Removal & Weathering Experts': 'Carbon Dioxide Removal & Enhanced Weathering Panels',
  'Historical & Colonial Economics Meta-Analyses': 'Historical & Colonial Economics Meta-Analyses',
  'Economic History & Cliometrics Audits': 'Economic History & Cliometrics Audits',
  'Labor, Development & Public Finance Meta-Analyses': 'Labor, Development & Public Finance Meta-Analyses',
  'Education & Learning Meta-Analyses': 'Education & Learning Meta-Analyses',
  'Political Science, Media & Sociology Meta-Analyses': 'Political Science, Media & Sociology Meta-Analyses',
  'Management, Work & Finance Meta-Analyses': 'Management, Work & Finance Meta-Analyses',
  'AI, Computing & HCI Meta-Analyses': 'AI, Computing & HCI Meta-Analyses',
  'Ecology, Agriculture & Earth Science Meta-Analyses': 'Ecology, Agriculture & Earth Science Meta-Analyses',
  'Genetics & Evolutionary Biology Meta-Analyses': 'Genetics & Evolutionary Biology Meta-Analyses',
  'Law & Justice Meta-Analyses': 'Law & Justice Meta-Analyses',
  'Public Policy & Social Program Meta-Analyses': 'Public Policy & Social Program Meta-Analyses',
  'US What Works Clearinghouse (WWC)': 'US What Works Clearinghouse (WWC)',
  'J-PAL Policy Insights': 'J-PAL Policy Insights (Global RCT Syntheses)',
  'Copenhagen Consensus Center': 'Copenhagen Consensus Center (Best Things First)',
  'Water, Fisheries & Climate Audits': 'Water, Fisheries & Climate Audits',
  'Comparative Democracy & Governance Audits': 'Comparative Democracy & Governance Audits',
  'Higher Education & Labor Economics Audits': 'Higher Education & Labor Economics Audits',
  'Presidential Greatness Project (APSA)': 'Presidential Greatness Project (APSA 2024)',
  'Siena College Presidential Experts': 'Siena College Presidential Experts (2022)',
  'ArchaeoGLOBE Archaeologists (Science)': 'ArchaeoGLOBE Archaeologists (Science 2019)',
  'World Management Survey (LSE / Stanford)': 'World Management Survey (Bloom, Sadun & Van Reenen)',
  'Terrorism Consensus Panel (Schmid)': 'Terrorism Consensus Definition (Schmid 2011/2012)',
  'Poland (Panel Ekonomistów „Rzeczpospolitej”)': 'Poland (Panel Ekonomistów „Rzeczpospolitej”)',
  'National Tax Association Economists (Slemrod)': 'National Tax Association (Slemrod 1934–2013)',
  'AEA Gender & Economic Policy (May et al.)': 'AEA Gender Gap Survey (May, McGarvey & Whaples)',
  'Voting-Theory Specialists (Laslier)': 'Voting-Theory Specialists (Laslier 2012)',
  'Dyslexia Delphi Consensus (JCPP 2025)': 'Dyslexia Delphi Consensus (Carroll et al. 2025)',
  'Global Biodiversity Experts (Isbell et al.)': 'Global Biodiversity Experts (Isbell et al. 2022)',
  'European Toxicologists vs. Public (ETH Zurich)': 'European Toxicologists vs. Public (ETH Zurich)',
  'Planetary Science Taxonomy Audit (Metzger et al.)': 'Planetary Science Taxonomy Audit (Metzger et al.)',
  'US Health Economists (Morrisey & Cawley)': 'US Health Economists (Morrisey & Cawley 2008)',
  'Menino Survey of Mayors (Boston University)': 'Menino Survey of Mayors (Boston University 2025)',
  'Federal Judges (FJC Civil Trials & Rule 11)': 'Federal Judges (FJC Civil Trials & Rule 11)',
  'State Sentencing Judges (Virginia NVRA)': 'State Sentencing Judges (Virginia NVRA 2018)',
  'Quality of Government (QoG) Expert Survey': 'Quality of Government (QoG) Expert Survey 2020',
  'Ice-Sheet & Sea-Level Experts (Bamber SEJ)': 'Ice-Sheet & Sea-Level Experts (Bamber 2019 SEJ)',
  'Coral Reef & Marine Scientists (Eddy et al.)': 'Coral Reef & Marine Scientists (Eddy 2018)',
  'Evolutionary Medicine Experts (Grunspan Delphi)': 'Evolutionary Medicine Experts (Grunspan Delphi)',
  'Disorders of Consciousness Clinical Audits (Laureys et al.)': 'Disorders of Consciousness Audits (Wang/Laureys)',
  'WHO Foodborne Disease Experts (FERG)': 'WHO Foodborne Disease Experts (FERG 2016)',
  'International Cancer Microbiome Consortium (ICMC)': 'International Cancer Microbiome Consortium (ICMC)',
  'Energy & Decarbonization Expert Elicitations': 'Energy & Decarbonization Elicitations (PNAS)',
  'Psychotherapy Expert Delphi (Norcross et al.)': 'Psychotherapy Expert Delphi (Norcross 2022)',
  'Cognitive Performance Experts (RDoC Delphi)': 'Cognitive Performance Experts (RDoC Delphi)',
};

const PANEL_COHORTS = __PANEL_COHORTS_JSON__;
const PANEL_SOURCE_TYPES = __PANEL_SOURCE_TYPES_JSON__;
const SOURCE_TYPE_LABELS = {
  academic: 'Academic panel',
  practitioner: 'Practitioner / executive survey',
  clearinghouse: 'Empirical clearinghouse',
  meta: 'Meta-Analysis',
};

function slugify(d) {
  const base = (d.panel + '-' + d.title).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  return base || 'poll';
}

function escapeHtml(s) {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function computeMaj(c) {
  if (!c || !c.total) return 'N/A';
  const active = (c.total || 0) - (c.dna || 0) - (c.no || 0);
  if (active <= 0) return 'N/A';
  const ag = 100 * ((c.sa || 0) + (c.a || 0)) / active;
  const dg = 100 * ((c.sd || 0) + (c.d || 0)) / active;
  const u = 100 * (c.u || 0) / active;
  if (ag >= 70) return 'Strong Agree';
  if (dg >= 70) return 'Strong Disagree';
  if (ag >= 50) return 'Agree';
  if (dg >= 50) return 'Disagree';
  if (ag >= 40 && (ag - dg) >= 20) return 'Lean Agree';
  if (dg >= 40 && (dg - ag) >= 20) return 'Lean Disagree';
  if (u >= 40 && u > ag && u > dg) return 'Uncertain';
  return 'Mixed';
}

function computeProvisoMaj(p) {
  if (!p) return 'Mixed';
  if (p.maj) return p.maj;
  const ag = (p.p_a || 0) + (p.p_ap || 0);
  const dg = p.p_d || 0;
  if (ag >= 70) return 'Strong Agree';
  if (dg >= 70) return 'Strong Disagree';
  if (ag >= 50) return 'Agree';
  if (dg >= 50) return 'Disagree';
  if (ag >= 40 && (ag - dg) >= 20) return 'Lean Agree';
  if (dg >= 40 && (dg - ag) >= 20) return 'Lean Disagree';
  return 'Mixed';
}

function parseDate(s) {
  if (!s) return new Date(2000, 0, 1);
  const d = new Date(s);
  return isNaN(d.getTime()) ? new Date(2000, 0, 1) : d;
}

function fmtScore(val, max) {
  if (val == null || isNaN(val)) return '0';
  if (max >= 20) return Number.isInteger(val) ? String(val) : val.toFixed(1);
  return val.toFixed(2);
}

function getCohort(q, d) {
  return (q && q.cohort) || (d && d.cohort) || (d && PANEL_COHORTS[d.panel]) || 'experts';
}

function formatCohortFooter(total, cohort) {
  const c = (cohort || 'experts').trim();
  if (!total) return escapeHtml(c);
  if (/^\d|\b(N\s*=|RCTs?|trials?|studies|meta-anal\w*|cohorts?|schemes|pairs|estimates|replications?|re-analyzed|reviews?|synthesis)\b/i.test(c)) {
    return escapeHtml(c);
  }
  return `${Number(total).toLocaleString()} ${escapeHtml(c)}`;
}

function fmtTick(t) {
  return Number(Number(t).toFixed(4)).toString();
}

function getQuoteCount(q) {
  if (!q) return 0;
  if (typeof q.qc === 'number') return q.qc;
  return Array.isArray(q.quotes) ? q.quotes.length : 0;
}

const VERDICT_CLASS = {
  'Strong Agree': 'verdict-strong-agree',
  'Agree': 'verdict-agree',
  'Lean Agree': 'verdict-lean-agree',
  'Lean Disagree': 'verdict-lean-disagree',
  'Disagree': 'verdict-disagree',
  'Strong Disagree': 'verdict-strong-disagree',
  'Uncertain': 'verdict-uncertain',
  'Mixed': 'verdict-mixed',
  'N/A': 'verdict-na',
};

function majBucket(maj) {
  if (maj === 'Strong Agree' || maj === 'Agree' || maj === 'Lean Agree') return 'agree';
  if (maj === 'Strong Disagree' || maj === 'Disagree' || maj === 'Lean Disagree') return 'disagree';
  if (maj === 'Uncertain' || maj === 'Mixed') return 'mixed';
  return 'other';
}

function renderBar(stats, totalRespondents, cohort) {
  if (!stats) return '';
  const segs = [
    { k: 'sa', p: stats.p_sa || 0, l: 'Strongly agree' },
    { k: 'a', p: stats.p_a || 0, l: 'Agree' },
    { k: 'u', p: stats.p_u || 0, l: 'Uncertain' },
    { k: 'd', p: stats.p_d || 0, l: 'Disagree' },
    { k: 'sd', p: stats.p_sd || 0, l: 'Strongly disagree' },
    { k: 'no', p: stats.p_no || 0, l: 'No opinion' },
  ].filter(s => s.p > 0);

  const bar = segs.map(s =>
    `<div class="bar-seg ${s.k}" style="flex:${s.p}" title="${s.l}: ${s.p}%">${s.p >= 9 ? Math.round(s.p) + '%' : ''}</div>`
  ).join('');

  const legend = segs.map(s =>
    `<span class="legend-item"><span class="legend-dot ${s.k}"></span>${s.l} ${s.p}%</span>`
  ).join('');

  return `<div class="bar-track">${bar}</div>
    <div class="bar-footer"><div class="bar-legend">${legend}</div><span>${formatCohortFooter(totalRespondents, cohort)}</span></div>`;
}

function getSharePair(q) {
  const opts = q && q.options ? q.options : [];
  if (opts.length !== 2 || q.multiSelect) return null;
  const isRest = lbl => /^(?:neutral|undecided)\s+or\s+/i.test(lbl || '');
  const isPos = lbl => /^(?:agree|support)/i.test(lbl || '');
  const pos = opts.find(o => isPos(o.label));
  const rest = opts.find(o => isRest(o.label));
  if (pos && rest) return { pos, rest };
  return null;
}

function classifyRating(r) {
  const min = r.min != null ? r.min : 1;
  const max = r.max != null ? r.max : 5;
  const minLbl = (r.minLabel || '').toLowerCase();
  const maxLbl = (r.maxLabel || '').toLowerCase();
  const isPct = minLbl.includes('%') || maxLbl.includes('%');
  if (r.rankScale) {
    return { kind: 'rank', isPct: false };
  }
  if (min === -2 && max === 2) {
    return { kind: 'bipolar-spectrum', isPct };
  }
  if (r.bipolar || (min < 0 && max > 0 && !r.unipolar)) {
    return { kind: r.bipolarTone === 'spectrum' ? 'bipolar-spectrum' : 'bipolar-agree', isPct };
  }
  if (r.polarity === 'falseness' || /extremely false/i.test(maxLbl)) {
    return { kind: 'bipolar-falseness', isPct };
  }
  if (r.unipolar || /unimportant|not at all important|\b(?:low|minor|no effect|none|lowest|not important|unknown)\b/i.test(minLbl)) {
    return { kind: 'unipolar', isPct };
  }
  const isBipolarAgree = (min === 1 && max === 5) ||
    /disagree|oppose|much less/i.test(minLbl) ||
    /agree|favor|much more|much greater/i.test(maxLbl);
  const isTwoPoleSpectrum = !isBipolarAgree && min === 0 && max === 100 &&
    /pure |structural |individual /i.test(minLbl);
  if (isBipolarAgree) return { kind: 'bipolar-agree', isPct };
  if (isTwoPoleSpectrum) return { kind: 'bipolar-spectrum', isPct };
  return { kind: 'unipolar', isPct };
}

function renderCategorical(q, cohort) {
  const who = escapeHtml(cohort || 'experts');
  const pair = getSharePair(q);
  if (pair) {
    const posP = Math.max(0, Math.min(100, pair.pos.pct || 0));
    const restP = Math.max(0, +(100 - posP).toFixed(1));
    const segs = [
      { k: 'a', p: posP, l: pair.pos.label, c: pair.pos.count },
      { k: 'rest', p: restP, l: pair.rest.label, c: pair.rest.count },
    ].filter(s => s.p > 0);
    const bar = segs.map(s =>
      `<div class="bar-seg ${s.k}" style="flex:${s.p}" title="${escapeHtml(s.l)}: ${s.p}%">${s.p >= 9 ? Math.round(s.p) + '%' : ''}</div>`
    ).join('');
    const legend = segs.map(s =>
      `<span class="legend-item"><span class="legend-dot ${s.k}"></span>${escapeHtml(s.l)} ${s.p}%</span>`
    ).join('');
    return `<div class="bar-track">${bar}</div>
      <div class="bar-footer"><div class="bar-legend">${legend}</div><span>${formatCohortFooter(q.total, cohort)}</span></div>`;
  }

  const opts = (q.options || []).slice(0, 15);
  if (!opts.length) return '';
  const maxPct = Math.max(...opts.map(o => Number(o.pct) || 0));
  const rows = opts.map(o => {
    const pVal = Number(o.pct) || 0;
    const width = Math.max(0.8, Math.min(100, pVal));
    const isTop = pVal === maxPct && maxPct > 0;
    const valHtml = o.count != null
      ? `${o.pct}% <span class="cat-count">(${o.count.toLocaleString()})</span>`
      : `${o.pct}%`;
    return `<div class="cat-row${isTop ? ' is-top' : ''}">
      <div class="cat-label">${escapeHtml(o.label)}</div>
      <div class="cat-bar-line">
        <div class="cat-track" title="${escapeHtml(o.label)}: ${o.pct}%"><div class="cat-fill" style="width:${width}%"></div></div>
        <span class="cat-val">${valHtml}</span>
      </div>
    </div>`;
  }).join('');
  const cohortNote = formatCohortFooter(q.total, cohort);
  const note = q.batteryLabel
    ? `${cohortNote} · ${q.batteryFooter || `each item rated separately (${q.batteryLabel})`}`
    : (q.multiSelect ? `${cohortNote} · multiple selections allowed` : cohortNote);
  return `<div class="cat-chart">
    <div class="cat-list">${rows}</div>
    <div class="cat-axis"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></div>
  </div>
  <div class="bar-footer"><span></span><span>${note}</span></div>`;
}

function renderProviso(q, cohort) {
  const p = q.proviso;
  if (!p) return '';
  const segs = [
    { k: 'sa', p: p.p_a || 0, l: 'Agree' },
    { k: 'a', p: p.p_ap || 0, l: 'Agree with proviso' },
    { k: 'd', p: p.p_d || 0, l: 'Disagree' },
  ].filter(s => s.p > 0);

  const bar = segs.map(s =>
    `<div class="bar-seg ${s.k}" style="flex:${s.p}" title="${s.l}: ${s.p}%">${s.p >= 9 ? Math.round(s.p) + '%' : ''}</div>`
  ).join('');

  const legend = segs.map(s =>
    `<span class="legend-item"><span class="legend-dot ${s.k}"></span>${s.l} ${s.p}%</span>`
  ).join('');

  let histHtml = '';
  if (q.history && q.history.length > 1) {
    const pts = q.history.map(h => `${h.year}: ${h.ag}%`).join(' · ');
    histHtml = `<div class="history-strip"><strong>Historical agreement (incl. provisos):</strong> ${escapeHtml(pts)}</div>`;
  }

  return `<div class="bar-track">${bar}</div>
    <div class="bar-footer"><div class="bar-legend">${legend}</div><span>${formatCohortFooter(q.total || p.total, cohort)}</span></div>
    ${histHtml}`;
}

function renderRating(q, cohort) {
  const r = q.rating;
  if (!r) return '';
  const who = escapeHtml(cohort || 'experts');
  const min = r.min != null ? r.min : 1;
  const max = r.max != null ? r.max : 5;
  const mid = r.mid != null ? r.mid : (min + max) / 2;
  const norm = Math.max(0, Math.min(1, (r.mean - min) / (max - min)));
  const posPct = norm * 100;
  const midPct = ((mid - min) / (max - min)) * 100;
  const meta = classifyRating(r);

  const minLbl = r.minLabel || `${fmtScore(min, max)} Strongly disagree`;
  const midLbl = r.midLabel || `${fmtScore(mid, max)} Neutral`;
  const maxLbl = r.maxLabel || `${fmtScore(max, max)} Strongly agree`;
  const unit = r.unit != null ? r.unit : (meta.isPct ? '%' : '');
  const isSigned = !!(r.signed || (min < 0 && max > 0));
  const fmtSigned = v => (isSigned && Number(v) > 0 ? `+${fmtScore(v, max)}` : fmtScore(v, max));
  const meanShort = `${fmtSigned(r.mean)}${unit}`;
  const meanStr = unit ? `${fmtSigned(r.mean)}${unit}` : `${fmtSigned(r.mean)} / ${fmtScore(max, max)}`;
  const bLabel = r.breakdownLabel || '';
  const parts = (r.breakdown || []).map(b => {
    const lbl = b.group || b.label || '';
    if (b.text) return `${escapeHtml(lbl)}: ${escapeHtml(b.text)}`;
    const val = b.mean != null ? b.mean : b.pct;
    return `${escapeHtml(lbl)} ${fmtScore(val, max)}${unit}`;
  }).join(' · ');
  const extraStr = [bLabel ? escapeHtml(bLabel) : '', parts ? (bLabel && !/^SD/i.test(bLabel) ? parts : parts) : ''].filter(Boolean).join(' · ');

  const tickCount = (min === 1 && max === 5) ? [1, 2, 3, 4, 5]
    : (min === 0 && max === 5) ? [0, 1, 2, 3, 4, 5]
    : (min === 0 && max === 10) ? [0, 2.5, 5, 7.5, 10]
    : [min, min + (max - min) * 0.25, mid, min + (max - min) * 0.75, max];
  const ticksHtml = `<div class="rating-ticks">${tickCount.map(t => `<span>${isSigned && Number(t) > 0 ? '+' : ''}${fmtTick(t)}${unit}</span>`).join('')}</div>`;

  const groupsArr = (Array.isArray(r.groups) && r.groups.length >= 2)
    ? r.groups
    : ((r.unipolar && Array.isArray(r.breakdown) && r.breakdown.length >= 4 && r.breakdown.every(b => typeof (b.mean ?? b.pct) === 'number'))
      ? r.breakdown.map(b => ({ label: b.group || b.label, mean: b.mean ?? b.pct }))
      : null);

  if (groupsArr) {
    const isRank = !!r.rankScale || meta.kind === 'rank';
    const isCompact = !isRank && (groupsArr.length > 6 || !!r.compactGroups);
    const groupRows = groupsArr.map((g, gIdx) => {
      const gLbl = escapeHtml(g.label || g.group || '');
      const gMean = Number(g.mean);
      const gNorm = Math.max(0, Math.min(1, (gMean - min) / (max - min)));
      const gPos = gNorm * 100;
      const gValStr = isRank
        ? `Rank ${fmtScore(gMean, max)} / ${fmtScore(max, max)}`
        : (unit ? `${fmtSigned(gMean)}${unit}` : `${fmtSigned(gMean)} / ${fmtScore(max, max)}`);
      let trackHtml = '';
      if (isRank) {
        const gPromPct = Math.max(12, Math.min(100, ((max + 0.5 - gMean) / (max - min + 0.5)) * 100));
        const gTone = (gIdx === 0 || gMean <= (min + 1.3)) ? 'ev-strong-agree' : '';
        trackHtml = `<div class="rating-bar-track" title="${gLbl}: ${escapeHtml(gValStr)}">
          <div class="rating-bar-fill ${gTone}" style="width:${gPromPct.toFixed(1)}%"></div>
        </div>`;
      } else if (meta.kind === 'unipolar') {
        const gTone = gNorm >= 0.70 ? 'ev-strong-agree' : (gNorm >= 0.50 ? '' : (gNorm >= 0.35 ? 'ev-mixed' : 'ev-disagree'));
        trackHtml = `<div class="rating-bar-track" title="${gLbl}: ${escapeHtml(gValStr)}">
          <div class="rating-bar-fill ${gTone}" style="width:${gPos.toFixed(1)}%"></div>
        </div>`;
      } else {
        const gLeft = Math.min(gPos, midPct);
        const gWidth = Math.max(0.8, Math.abs(gPos - midPct));
        const zeroTol = (max - min) * 0.015;
        const gTone = meta.kind === 'bipolar-spectrum'
          ? 'is-neutral'
          : meta.kind === 'bipolar-falseness'
          ? (gNorm >= 0.57 ? 'is-disagree' : (gNorm <= 0.43 ? 'is-agree' : 'is-mixed'))
          : (min < 0 && max > 0 && mid === 0
            ? (gMean > zeroTol ? 'is-agree' : (gMean < -zeroTol ? 'is-disagree' : 'is-mixed'))
            : (gNorm >= 0.57 ? 'is-agree' : (gNorm <= 0.43 ? 'is-disagree' : 'is-mixed')));
        trackHtml = `<div class="rating-dot-stage" title="${gLbl}: ${escapeHtml(gValStr)}">
          <div class="rating-rail">
            <div class="rating-mid-tick" style="left:${midPct.toFixed(1)}%"></div>
            <div class="rating-span ${gTone}" style="left:${gLeft.toFixed(1)}%;width:${gWidth.toFixed(1)}%"></div>
            <div class="rating-dot ${gTone}" style="left:${gPos.toFixed(1)}%"></div>
          </div>
        </div>`;
      }
      if (isCompact) {
        const compactVal = r.unit != null
          ? `${fmtSigned(gMean)}${r.unit}`
          : (meta.isPct
            ? `${fmtSigned(gMean)}%`
            : (max >= 100 ? fmtSigned(gMean) : `${fmtSigned(gMean)} / ${fmtScore(max, max)}`));
        return `<div class="rating-group-row">
          <span class="rating-group-name">${gLbl}</span>
          ${trackHtml}
          <span class="rating-group-val">${escapeHtml(compactVal)}</span>
        </div>`;
      }
      return `<div class="rating-group-row">
        <div class="rating-group-head">
          <span class="rating-group-name">${gLbl}</span>
          <span class="rating-group-val">${escapeHtml(gValStr)}</span>
        </div>
        ${trackHtml}
      </div>`;
    }).join('');
    const footerLeft = r.footerLabel
      ? escapeHtml(r.footerLabel)
      : (extraStr ? extraStr : `<strong>Mean ${escapeHtml(meanStr)}</strong> (${groupsArr.length} items)`);
    return `<div class="rating-wrap">
      <div class="rating-scale-labels">
        <span>${escapeHtml(minLbl)}</span>
        ${(meta.kind === 'unipolar' || isRank) ? '' : `<span>${escapeHtml(midLbl)}</span>`}
        <span>${escapeHtml(maxLbl)}</span>
      </div>
      <div class="rating-group-list${isCompact ? ' is-compact' : ''}">${groupRows}</div>
      ${(isRank || isCompact) ? '' : ticksHtml}
      <div class="rating-breakdown">
        <span>${footerLeft}</span>
        <span>${formatCohortFooter(q.total, cohort)}</span>
      </div>
    </div>`;
  }

  if (meta.kind === 'unipolar') {
    const insideLabel = posPct >= 18;
    return `<div class="rating-wrap">
      <div class="rating-scale-labels">
        <span>${escapeHtml(minLbl)}</span>
        <span>${escapeHtml(maxLbl)}</span>
      </div>
      <div class="rating-bar-track" title="Mean: ${escapeHtml(meanStr)}">
        <div class="rating-bar-fill" style="width:${posPct.toFixed(1)}%">${insideLabel ? escapeHtml(meanShort) : ''}</div>
        ${insideLabel ? '' : `<span class="rating-bar-callout" style="left:${posPct.toFixed(1)}%">${escapeHtml(meanShort)}</span>`}
      </div>
      ${ticksHtml}
      <div class="rating-breakdown">
        <span><strong>Mean ${escapeHtml(meanStr)}</strong>${extraStr ? ' · ' + extraStr : ''}</span>
        <span>${formatCohortFooter(q.total, cohort)}</span>
      </div>
    </div>`;
  }

  const left = Math.min(posPct, midPct);
  const width = Math.max(0.8, Math.abs(posPct - midPct));
  const tone = meta.kind === 'bipolar-spectrum'
    ? 'is-neutral'
    : meta.kind === 'bipolar-falseness'
    ? (norm >= 0.57 ? 'is-disagree' : (norm <= 0.43 ? 'is-agree' : 'is-mixed'))
    : (norm >= 0.57 ? 'is-agree' : (norm <= 0.43 ? 'is-disagree' : 'is-mixed'));

  return `<div class="rating-wrap">
    <div class="rating-scale-labels">
      <span>${escapeHtml(minLbl)}</span>
      <span>${escapeHtml(midLbl)}</span>
      <span>${escapeHtml(maxLbl)}</span>
    </div>
    <div class="rating-dot-stage" title="Mean score: ${escapeHtml(meanStr)}">
      <span class="rating-dot-val" style="left:${posPct.toFixed(1)}%">${escapeHtml(meanShort)}</span>
      <div class="rating-rail">
        <div class="rating-mid-tick" style="left:${midPct.toFixed(1)}%"></div>
        <div class="rating-span ${tone}" style="left:${left.toFixed(1)}%;width:${width.toFixed(1)}%"></div>
        <div class="rating-dot ${tone}" style="left:${posPct.toFixed(1)}%"></div>
      </div>
    </div>
    ${ticksHtml}
    <div class="rating-breakdown">
      <span><strong>Mean ${escapeHtml(meanStr)}</strong>${extraStr ? ' · ' + extraStr : ''}</span>
      <span>${formatCohortFooter(q.total, cohort)}</span>
    </div>
  </div>`;
}

function renderEvidence(q, cohort, dRef = null) {
  const ev = q.evidence;
  if (!ev) return '';
  const plainEv = (q && q.plainSummary && q.plainSummary.trim()) ? q.plainSummary.trim() : (ev.summary || '');
  const fillCls = ev.tone === 'strong-agree' ? 'ev-strong-agree'
    : ev.tone === 'agree' ? 'ev-agree'
    : ev.tone === 'disagree' ? 'ev-disagree'
    : 'ev-mixed';
  const toneCls = ev.tone === 'strong-agree' ? 'ev-tone-strong-agree'
    : ev.tone === 'agree' ? 'ev-tone-agree'
    : ev.tone === 'disagree' ? 'ev-tone-disagree'
    : 'ev-tone-mixed';
  const metaRight = ev.metaRight || formatCohortFooter(q.total, cohort);

  if (ev.display === 'verdict' || ev.barPct == null) {
    return `<div class="ev-verdict-box ${toneCls}">
      <div class="ev-verdict-head">
        <span class="ev-verdict-pill ${fillCls}">${escapeHtml(ev.scoreText || ev.verdict || '')}</span>
        ${ev.metric ? `<span class="ev-verdict-metric">${escapeHtml(ev.metric)}</span>` : ''}
        <span class="ev-meta-right">${escapeHtml(metaRight)}</span>
      </div>
      ${plainEv ? `<div class="ev-summary-line"><strong>In plain English:</strong> ${escapeHtml(plainEv)}</div>` : ''}
      ${renderJargonOnly(q, dRef)}
    </div>`;
  }

  const pct = Math.max(2, Math.min(100, Number(ev.barPct) || 0));
  const inside = pct >= 26;
  const breakevenPct = ev.breakevenPct != null ? ev.breakevenPct : null;

  return `<div class="rating-wrap">
    <div class="rating-scale-labels">
      <span>${escapeHtml(ev.scaleLeft || '0.0')}</span>
      ${ev.scaleMid ? `<span>${escapeHtml(ev.scaleMid)}</span>` : ''}
      <span>${escapeHtml(ev.scaleRight || '')}</span>
    </div>
    <div class="rating-bar-track" title="${escapeHtml(ev.metric + ': ' + ev.scoreText)}">
      ${breakevenPct != null ? `<div class="ev-breakeven" style="left:${breakevenPct}%" title="1.0x breakeven threshold"></div>` : ''}
      <div class="rating-bar-fill ${fillCls}" style="width:${pct.toFixed(1)}%">${inside ? escapeHtml(ev.scoreText) : ''}</div>
      ${inside ? '' : `<span class="rating-bar-callout" style="left:${pct.toFixed(1)}%">${escapeHtml(ev.scoreText)}</span>`}
    </div>
    ${plainEv ? `<div class="ev-summary-line"><strong>In plain English:</strong> ${escapeHtml(plainEv)}</div>` : ''}
    ${renderJargonOnly(q, dRef)}
    <div class="rating-breakdown">
      <span><strong>${escapeHtml(ev.metric)}: ${escapeHtml(ev.scoreText)}</strong></span>
      <span>${escapeHtml(metaRight)}</span>
    </div>
  </div>`;
}

function shortCohortNoun(cohort) {
  let c = String(cohort || 'experts').trim().replace(/\s*\([^)]*\)\s*/g, ' ').replace(/\s+/g, ' ').trim();
  if (!c || c.length > 52) return 'respondents';
  return c;
}

const JARGON_DICT = [
  { rx: /\b(?:hedges['’]?\s*g|cohen['’]?\s*d|\bsmd\b|standardized mean difference)\b/i, term: "Effect size (g / d / SMD)", def: "Measures size of change in standard-deviation units: ~0.2 small, ~0.5 medium, ~0.8 large." },
  { rx: /\b(?:odds ratio|\bor\b(?=\s*[:=]?\s*\d))/i, term: "Odds ratio (OR)", def: "Compares odds of an outcome between two groups. 1.0 means no difference." },
  { rx: /\b(?:relative risk|risk ratio|\brr\b(?=\s*[:=]?\s*\d)|hazard ratio|\bhr\b(?=\s*[:=]?\s*\d))/i, term: "Risk / Hazard ratio (RR / HR)", def: "1.0 means no difference; 0.80 means 20% lower risk; 1.20 means 20% higher risk." },
  { rx: /\b95%\s*(?:ci|cri)\b/i, term: "95% CI / CrI", def: "Plausible range for the true effect. If it crosses the no-effect line, the result is uncertain." },
  { rx: /\b(?:i²|i-squared|heterogeneity)\b/i, term: "Heterogeneity (I²)", def: "How much study results differ from each other. High values mean context matters." },
  { rx: /\b(?:publication bias|trim-and-fill|fat-pet|robma|pet-peese|egger)\b/i, term: "Publication bias", def: "Journals publish dramatic results more often than null ones, which inflates raw averages." },
  { rx: /\brange[- ]restriction\b/i, term: "Range-restriction", def: "Hiring data only measures people already hired, so older formulas over-corrected the scores." },
  { rx: /\b(?:network meta-analysis|\bnma\b)\b/i, term: "Network meta-analysis", def: "Compares multiple treatments at once using both direct and indirect trial links." },
  { rx: /\bumbrella review\b/i, term: "Umbrella review", def: "A meta-analysis that gathers and ranks existing meta-analyses on one topic." },
  { rx: /\bspatial autocorrelation\b/i, term: "Spatial autocorrelation", def: "Nearby regions share hidden traits, which can make chance patterns look statistically significant." },
  { rx: /\b(?:instrumental variable|\b2sls\b)\b/i, term: "Instrumental variable (IV)", def: "Uses an outside factor to separate true cause-and-effect from correlation." },
  { rx: /\bcliometrics\b/i, term: "Cliometrics", def: "Economic history that tests historical claims with quantitative data and statistical models." },
  { rx: /\b(?:extractive institution|settler mortality)\b/i, term: "Extractive institutions", def: "Rules built to concentrate power or wealth for elites rather than protect broad property rights." },
  { rx: /\bGRADE\b/, term: "GRADE", def: "A standard medical rating of evidence certainty from Very Low to High." },
  { rx: /\belasticity\b/i, term: "Elasticity", def: "Percent change in one outcome for each 1% change in a price, wage, or policy lever." },
  { rx: /\bphillips curve\b/i, term: "Phillips curve", def: "The short-run trade-off between lower unemployment and higher inflation." },
  { rx: /\bmoral hazard\b/i, term: "Moral hazard", def: "When protection from losses leads people or firms to take larger risks." },
  { rx: /\bpurchasing power parity|\bppp\b/i, term: "PPP", def: "Compares currencies by what the same basket of goods costs in each country." },
  { rx: /\boperational validity\b/i, term: "Operational validity (r)", def: "How strongly a hiring test predicts job performance (0 = no link, 1 = perfect link)." },
  { rx: /\bheritability\b/i, term: "Heritability", def: "Share of trait variation within a group linked to genetic differences, not individual destiny." },
  { rx: /\bmicrofoundations?\b/i, term: "Microfoundations", def: "Building national economic models from how individual households and firms make decisions." },
  { rx: /\bstabilization polic(?:y|ies)\b/i, term: "Stabilization policy", def: "Government tax, spending, or interest-rate actions used to calm recessions and inflation." },
  { rx: /\bquantitative easing\b/i, term: "Quantitative easing (QE)", def: "Central banks buying long-term bonds with newly created money to lower borrowing costs." },
  { rx: /\bfiscal multiplier\b/i, term: "Fiscal multiplier", def: "How much total GDP changes for each $1 change in government spending or taxes." },
  { rx: /\binflation expectations?\b/i, term: "Inflation expectations", def: "What households and firms think future prices will do, which affects wages and prices today." },
  { rx: /\bliquidity trap\b/i, term: "Liquidity trap", def: "When interest rates hit near zero and cutting rates further stops boosting spending." },
  { rx: /\bcomparative advantage\b/i, term: "Comparative advantage", def: "When a country produces a good at a lower trade-off cost than another country." },
  { rx: /\bdeadweight loss\b/i, term: "Deadweight loss", def: "Value lost to society when a tax, cap, or monopoly stops mutually useful trades." },
  { rx: /\bexternalit(?:y|ies)\b/i, term: "Externality", def: "A cost or benefit (such as pollution) that falls on bystanders outside a sale." },
  { rx: /\bmonopson(?:y|ies)\b/i, term: "Monopsony", def: "A market with only one main buyer—often an employer that can push wages down." },
  { rx: /\bantitrust\b/i, term: "Antitrust", def: "Competition laws that limit monopolies, price-fixing, and harmful mergers." },
  { rx: /\byield curve\b/i, term: "Yield curve", def: "Chart comparing interest rates on short-term versus long-term government bonds." },
  { rx: /\bcarbon pricing|carbon tax\b/i, term: "Carbon pricing", def: "Charging a fee or permit price per ton of greenhouse-gas emissions." },
  { rx: /\bnegative income tax\b/i, term: "Negative income tax", def: "A system that pays cash to low earners and phases out as wages rise." },
  { rx: /\binflation targeting\b/i, term: "Inflation targeting", def: "A central bank committing to steer inflation toward a public goal, often 2%." },
  { rx: /\bdebt ceiling\b/i, term: "Debt ceiling", def: "A legal cap on how much money a government may borrow without a new vote." },
  { rx: /\brent control\b/i, term: "Rent control", def: "Laws that cap how much landlords can charge or raise rent each year." },
  { rx: /\bminimum wage\b/i, term: "Minimum wage", def: "The lowest hourly pay employers may legally give covered workers." },
  { rx: /\bmonopol(?:y|ies)\b/i, term: "Monopoly", def: "A single firm dominating a market with little or no competition." },
  { rx: /\boligopol(?:y|ies)\b/i, term: "Oligopoly", def: "A market controlled by a few large firms whose choices affect each other." },
  { rx: /\boriginalism\b/i, term: "Originalism", def: "Interpreting a constitution using its public meaning when it was written or adopted." },
  { rx: /\btextualism\b/i, term: "Textualism", def: "Interpreting laws strictly by the ordinary meaning of their written words." },
  { rx: /\bstare decisis\b/i, term: "Stare decisis", def: "The rule that courts generally follow past rulings on similar legal questions." },
  { rx: /\bqualified immunity\b/i, term: "Qualified immunity", def: "A legal shield protecting officials from civil lawsuits unless they broke clearly established law." },
  { rx: /\bjudicial review\b/i, term: "Judicial review", def: "A court's power to strike down laws or executive actions that violate the constitution." },
  { rx: /\bchevron deference\b/i, term: "Chevron deference", def: "Former U.S. rule telling courts to accept reasonable agency readings of unclear statutes." },
  { rx: /\bphysicalism\b/i, term: "Physicalism", def: "The view that everything—including the mind and consciousness—is physical or rests on physical facts." },
  { rx: /\bcompatibilism\b/i, term: "Compatibilism", def: "The view that free will can exist even if physical laws fully determine our choices." },
  { rx: /\bconsequentialism\b/i, term: "Consequentialism", def: "Ethical view judging an action as right or wrong purely by its outcomes." },
  { rx: /\bdeontolog(?:y|ical)\b/i, term: "Deontology", def: "Ethical view judging actions by moral rules and duties, not just consequences." },
  { rx: /\bmoral realism\b/i, term: "Moral realism", def: "The view that objective moral truths exist independent of personal opinions." },
  { rx: /\bepistemic\b/i, term: "Epistemic", def: "Relating to knowledge, evidence, or how we tell whether a claim is justified." },
  { rx: /\bp[- ]values?\b/i, term: "p-value", def: "Probability of seeing a result at least this extreme if no real effect existed (not the chance a claim is true)." },
  { rx: /\b(?:randomized controlled trials?|\brcts?\b)\b/i, term: "RCT", def: "A trial that assigns people by chance to a treatment or comparison group to test cause and effect." },
  { rx: /\bconfound(?:ing|ers?)\b/i, term: "Confounding", def: "A hidden third factor affecting both cause and outcome, making a link look real when it is not." },
  { rx: /\bbayesian\b/i, term: "Bayesian", def: "Updating the probability of a claim by combining prior belief with new evidence." },
  { rx: /\bregression discontinuity\b/i, term: "Regression discontinuity", def: "A method comparing people just above and just below a strict cutoff rule to isolate causal impact." },
  { rx: /\bdifference-in-differences|\bdid\b(?=\s+(?:design|study|model|estimate))/i, term: "Difference-in-differences", def: "Comparing before-and-after changes in a treated group against an untreated comparison group." },
  { rx: /\bsycophanc(?:y|tic)\b/i, term: "Sycophancy", def: "An AI model agreeing with or flattering users even when the user is wrong." },
  { rx: /\bai alignment\b/i, term: "AI alignment", def: "Making AI systems reliably pursue the goals and values humans actually intend." },
  { rx: /\bequilibrium climate sensitivity|\becs\b/i, term: "Climate sensitivity (ECS)", def: "Long-term global warming expected after atmospheric CO₂ doubles and stabilizes." },
  { rx: /\bbiomarkers?\b/i, term: "Biomarker", def: "A measurable body sign (such as a blood protein) used to track health, disease, or aging." },
  { rx: /\bgermline\b/i, term: "Germline editing", def: "Gene edits made to eggs, sperm, or embryos that pass down to future children." },
  { rx: /\bsomatic\b/i, term: "Somatic editing", def: "Gene edits made to non-reproductive body cells that do not pass to children." },
  { rx: /\bdual[- ]class\b/i, term: "Dual-class shares", def: "Stock setup giving founders extra votes per share compared with outside investors." },
  { rx: /\bfair value\b/i, term: "Fair value accounting", def: "Listing assets at current market value instead of original purchase price." },
  { rx: /\bifrs\b/i, term: "IFRS", def: "International accounting rules used by public companies across most of the world outside the U.S." },
  { rx: /\bgaap\b/i, term: "GAAP", def: "The standard U.S. accounting rules companies use in financial reports." },
  { rx: /\bfiduciar(?:y|ies)\b/i, term: "Fiduciary", def: "Someone legally bound to act in the best financial interest of another person or group." },
  { rx: /\bshareholder primacy\b/i, term: "Shareholder primacy", def: "The corporate rule that boards should put shareholders' financial returns first." },
  { rx: /\bpopulism\b/i, term: "Populism", def: "Politics framing society as a clash between 'ordinary people' and a 'corrupt elite.'" },
  { rx: /\bgerrymandering\b/i, term: "Gerrymandering", def: "Drawing voting-district borders to give one party an unfair seat advantage." },
  { rx: /\bproportional representation\b/i, term: "Proportional representation", def: "Voting system where parties win seats roughly matching their share of total votes." },
  { rx: /\bdeterrence\b/i, term: "Deterrence", def: "Preventing an action (like crime or attack) by raising the threat of punishment or retaliation." },
];

function getJargonDefs(q, dRef) {
  const m = q && q.meta;
  const hay = [
    q && q.label || '',
    q && q.text || '',
    m && m.metric || '',
    m && m.plainSummary || '',
    q && q.evidence && q.evidence.metric || '',
    q && q.evidence && q.evidence.summary || '',
    dRef && dRef.title || '',
  ].join(' ');
  const found = [];
  for (const item of JARGON_DICT) {
    if (item.rx.test(hay)) found.push(item);
    if (found.length >= 2) break;
  }
  return found;
}

function renderJargonOnly(q, dRef) {
  const defs = getJargonDefs(q, dRef);
  if (!defs.length) return '';
  return `<div class="jargon-gloss">${defs.map(x => `<strong>${escapeHtml(x.term)}:</strong> ${escapeHtml(x.def)}`).join(' · ')}</div>`;
}

function buildAutoMetaSummary(m) {
  const rows = Array.isArray(m && m.rows) ? m.rows : [];
  if (!rows.length) return '';
  const nullVal = m.nullVal != null ? Number(m.nullVal) : 0;
  const sig = rows.filter(r => r.dir !== 'null' && !(r.lo != null && r.hi != null && r.lo <= nullVal && r.hi >= nullVal));
  const nulls = rows.filter(r => r.dir === 'null' || (r.lo != null && r.hi != null && r.lo <= nullVal && r.hi >= nullVal));
  if (sig.length) {
    const top = sig.reduce((a, b) => Math.abs(b.est - nullVal) > Math.abs(a.est - nullVal) ? b : a, sig[0]);
    const tail = nulls.length ? ` ${nulls.length} of ${rows.length} rows cross the no-effect line and stay uncertain.` : '';
    return `Largest clear result: "${top.label}" (${top.valText || top.est}).${tail}`;
  }
  return `All ${rows.length} plotted estimates cross the no-effect line, so a true zero effect cannot be ruled out.`;
}

function renderPlainExplainer(q, d, cohort) {
  const who = shortCohortNoun(cohort);
  const whoCap = who.charAt(0).toUpperCase() + who.slice(1);
  const customSummary = (q && q.plainSummary) ? String(q.plainSummary).trim() : '';
  const plainQ = (q && q.plainQ) ? String(q.plainQ).trim() : '';
  let verdictText = '';

  if (!customSummary) {
    if (q.consensus) {
      const c = q.consensus;
      const agree = Math.round((c.p_sa || 0) + (c.p_a || 0));
      const sa = Math.round(c.p_sa || 0);
      const disagree = Math.round((c.p_sd || 0) + (c.p_d || 0));
      const sd = Math.round(c.p_sd || 0);
      const u = Math.round(c.p_u || 0);
      if (agree >= 75) {
        const strongNote = sa > 0 ? ` (${sa}% strongly)` : '';
        const uTail = u > 0 ? `, ${disagree}% disagree, and ${u}% are uncertain.` : ` and ${disagree}% disagree.`;
        verdictText = `Strong agreement. ${agree}% of ${who} agree${strongNote}${uTail}`;
      } else if (disagree >= 75) {
        const strongNote = sd > 0 ? ` (${sd}% strongly)` : '';
        const uTail = u > 0 ? `, ${agree}% agree, and ${u}% are uncertain.` : ` and ${agree}% agree.`;
        verdictText = `Strong disagreement. ${disagree}% of ${who} disagree${strongNote}${uTail}`;
      } else if (agree >= 55) {
        const qualifier = disagree < 5
          ? (u >= 15 ? 'with notable uncertainty' : 'with little opposition')
          : 'with some disagreement';
        const uTail = u > 0 ? `, ${disagree}% disagree, and ${u}% are uncertain.` : ` and ${disagree}% disagree.`;
        verdictText = `Majority agreement, ${qualifier}. ${agree}% of ${who} agree${uTail}`;
      } else if (disagree >= 55) {
        const qualifier = agree < 5
          ? (u >= 15 ? 'with notable uncertainty' : 'with little support')
          : 'with some support';
        const uTail = u > 0 ? `, ${agree}% agree, and ${u}% are uncertain.` : ` and ${agree}% agree.`;
        verdictText = `Majority disagreement, ${qualifier}. ${disagree}% of ${who} disagree${uTail}`;
      } else if (u >= 40) {
        verdictText = `High uncertainty. ${u}% of ${who} are unsure (${agree}% agree, ${disagree}% disagree), so this question stays unsettled.`;
      } else {
        const uTail = u > 0 ? `, ${disagree}% disagree, and ${u}% are uncertain.` : ` and ${disagree}% disagree.`;
        verdictText = `No consensus. ${whoCap} are split: ${agree}% agree${uTail}`;
      }
      if (c.w_sa != null && c.w_a != null) {
        const wAgree = Math.round((c.w_sa || 0) + (c.w_a || 0));
        if (Math.abs(wAgree - agree) >= 8) {
          verdictText += ` Weighting by self-rated confidence moves agreement to ${wAgree}%.`;
        }
      }
    } else if (q.type === 'proviso' && q.proviso) {
      const p = q.proviso;
      const totAg = Math.round((p.p_a || 0) + (p.p_ap || 0));
      verdictText = `${totAg}% of ${who} agree overall (${Math.round(p.p_a || 0)}% without conditions and ${Math.round(p.p_ap || 0)}% with conditions or caveats). ${Math.round(p.p_d || 0)}% disagree.`;
      if (Array.isArray(q.history) && q.history.length > 1) {
        const first = q.history[0];
        const last = q.history[q.history.length - 1];
        verdictText += ` Over time, agreement moved from ${first.ag}% (${first.year}) to ${last.ag}% (${last.year}).`;
      }
    } else if ((q.type === 'categorical' || (q.options && q.options.length > 0)) && q.options && q.options.length) {
      const pair = getSharePair(q);
      if (pair && pair.pos && pair.rest) {
        verdictText = `${pair.pos.pct}% of ${who} chose "${pair.pos.label}", compared with ${pair.rest.pct}% who chose "${pair.rest.label}".`;
      } else {
        const sorted = [...q.options].sort((a, b) => (Number(b.pct) || 0) - (Number(a.pct) || 0));
        const top = sorted[0];
        const second = sorted[1];
        if (top) {
          if (q.batteryLabel) {
            verdictText = `Each item was rated separately (${q.batteryLabel}). Highest: "${top.label}" (${top.pct}%)${second ? `, followed by "${second.label}" (${second.pct}%)` : ''}.`;
          } else if (q.multiSelect) {
            verdictText = `More than one answer was allowed. Top choice: "${top.label}" (${top.pct}%)${second ? `, followed by "${second.label}" (${second.pct}%)` : ''}.`;
          } else if ((Number(top.pct) || 0) >= 50) {
            verdictText = `A majority of ${who} (${top.pct}%) chose "${top.label}"${second ? `, ahead of "${second.label}" (${second.pct}%)` : ''}.`;
          } else {
            verdictText = `No single choice reached a majority. Most common answer: "${top.label}" (${top.pct}%)${second ? `, followed by "${second.label}" (${second.pct}%)` : ''}.`;
          }
        }
      }
    } else if (q.type === 'rating' && q.rating) {
      const r = q.rating;
      const min = r.min != null ? r.min : 1;
      const max = r.max != null ? r.max : 5;
      const mid = r.mid != null ? r.mid : (min + max) / 2;
      const meta = classifyRating(r);
      const unit = meta.isPct ? '%' : '';
      const groupsArr = (Array.isArray(r.groups) && r.groups.length >= 2) ? r.groups : null;
      if (groupsArr) {
        const isRank = !!r.rankScale || meta.kind === 'rank';
        const sorted = [...groupsArr].sort((a, b) => isRank ? (a.mean - b.mean) : (b.mean - a.mean));
        const best = sorted[0];
        const worst = sorted[sorted.length - 1];
        const fmtG = g => meta.isPct ? `${fmtScore(g.mean, max)}%` : `${fmtScore(g.mean, max)}/${fmtScore(max, max)}`;
        verdictText = `Across ${groupsArr.length} items on a ${fmtTick(min)}–${fmtTick(max)}${unit} scale, "${best.label || best.group}" scores ${isRank ? 'first' : 'highest'} (${fmtG(best)}) and "${worst.label || worst.group}" scores ${isRank ? 'last' : 'lowest'} (${fmtG(worst)}).`;
      } else {
        const meanStr = meta.isPct ? `${fmtScore(r.mean, max)}%` : `${fmtScore(r.mean, max)}/${fmtScore(max, max)}`;
        if (meta.kind === 'unipolar') {
          const pctMax = Math.round(Math.max(0, Math.min(1, (r.mean - min) / (max - min))) * 100);
          verdictText = `On a ${fmtTick(min)}–${fmtTick(max)}${unit} scale, the average score is ${meanStr} (${pctMax}% of the maximum).`;
        } else {
          const norm = Math.max(0, Math.min(1, (r.mean - min) / (max - min)));
          const side = norm >= 0.57 ? 'above the midpoint' : (norm <= 0.43 ? 'below the midpoint' : 'near the midpoint');
          verdictText = `On a ${fmtTick(min)}–${fmtTick(max)}${unit} scale (midpoint ${fmtTick(mid)}), the average score is ${meanStr}, which sits ${side}.`;
        }
      }
    } else if (q.type === 'open') {
      const qc = getQuoteCount(q);
      verdictText = qc > 0
        ? `This question used open answers with no fixed vote choices. Open the ${qc} expert comments below to read the views.`
        : 'This question used open answers with no fixed vote choices.';
    }
  }

  const gloss = renderJargonOnly(q, d);
  if (customSummary) {
    return `<div class="plain-explainer"><strong>In plain English:</strong> ${escapeHtml(customSummary)}${gloss}</div>`;
  }
  if (plainQ) {
    return `<div class="plain-explainer"><div><strong>In plain English:</strong> ${escapeHtml(plainQ)}</div>${verdictText ? `<div class="plain-result"><strong>Result:</strong> ${escapeHtml(verdictText)}</div>` : ''}${gloss}</div>`;
  }
  if (!verdictText && !gloss) return '';
  return `<div class="plain-explainer">${verdictText ? `<strong>In plain English:</strong> ${escapeHtml(verdictText)}` : ''}${gloss}</div>`;
}

function renderMeta(q, cohort, dRef = null) {
  const m = q.meta;
  if (!m) return '';
  const nullVal = m.nullVal != null ? Number(m.nullVal) : 0;
  const isLog = !!m.logScale;
  const minV = Number(m.min != null ? m.min : (isLog ? 0.5 : -1));
  const maxV = Number(m.max != null ? m.max : (isLog ? 2.0 : 1));
  const toX = v => {
    const num = Number(v);
    const pct = isLog
      ? ((Math.log(Math.max(1e-6, num)) - Math.log(Math.max(1e-6, minV))) / (Math.log(maxV) - Math.log(minV))) * 100
      : ((num - minV) / (maxV - minV)) * 100;
    return Math.max(1.5, Math.min(98.5, pct));
  };
  const nullX = toX(nullVal);
  const unit = m.unit || '';
  const fmtV = v => {
    const n = Number(v);
    if (m.fmt === 'pct') return `${n > 0 && !m.noPlus ? '+' : ''}${n.toFixed(1)}%`;
    if (isLog) return n.toFixed(2);
    return `${n > 0 && !m.noPlus ? '+' : ''}${n.toFixed(2)}${unit}`;
  };
  const rowsHtml = (m.rows || []).map(row => {
    const est = Number(row.est);
    const hasCI = row.lo != null && row.hi != null;
    const lo = hasCI ? Number(row.lo) : est;
    const hi = hasCI ? Number(row.hi) : est;
    const crossesNull = hasCI && lo <= nullVal && hi >= nullVal;
    const tone = (row.dir === 'null' || crossesNull)
      ? 'is-null'
      : row.dir === 'bad'
      ? 'is-bad'
      : row.dir === 'neutral'
      ? 'is-neutral'
      : 'is-good';
    const estX = toX(est);
    const loX = toX(lo);
    const hiX = toX(hi);
    const valText = row.valText || (hasCI
      ? `${fmtV(est)} [${fmtV(lo)}, ${fmtV(hi)}]`
      : fmtV(est));
    const titleText = `${row.label}: ${valText}${crossesNull ? ' (crosses null / n.s.)' : ''}`;
    return `<div class="meta-forest-row">
      <span class="meta-row-label">${escapeHtml(row.label)}</span>
      <div class="meta-track" title="${escapeHtml(titleText)}">
        <div class="meta-null-line" style="left:${nullX.toFixed(1)}%"></div>
        ${hasCI ? `<div class="meta-whisker ${tone}" style="left:${loX.toFixed(1)}%;width:${Math.max(0.8, hiX - loX).toFixed(1)}%"></div>` : ''}
        <div class="meta-point ${tone}" style="left:${estX.toFixed(1)}%"></div>
      </div>
      <span class="meta-row-val${tone === 'is-null' ? ' is-null' : ''}">${escapeHtml(valText)}</span>
    </div>`;
  }).join('');

  const nullLabel = m.nullLabel
    ? String(m.nullLabel)
    : (isLog && Math.abs(nullVal - 1) < 1e-9
      ? '1.0 (No effect)'
      : (Math.abs(nullVal) < 1e-9
        ? (m.fmt === 'pct' ? '0% (No effect)' : '0 (No effect)')
        : `${fmtV(nullVal)} (Ref)`));
  const chips = [
    m.studies ? `<span class="meta-chip">${escapeHtml(m.studies)}</span>` : '',
    m.design ? `<span class="meta-chip">Design: ${escapeHtml(m.design)}</span>` : '',
    m.pubBias ? `<span class="meta-chip">Pub bias: ${escapeHtml(m.pubBias)}</span>` : '',
    m.heterogeneity ? `<span class="meta-chip">${escapeHtml(m.heterogeneity)}</span>` : '',
  ].filter(Boolean).join('');

  const plainText = (m.plainSummary && m.plainSummary.trim()) ? m.plainSummary.trim() : buildAutoMetaSummary(m);
  const glossHtml = renderJargonOnly(q, dRef);
  const plainBoxHtml = (plainText || glossHtml)
    ? `<div class="meta-plain-box">${plainText ? `<strong>In plain English:</strong> ${escapeHtml(plainText)}` : ''}${glossHtml}</div>`
    : '';

  const showStartTick = nullX > 20;
  const showEndTick = nullX < 80;
  const nullEdgeCls = nullX <= 12 ? ' is-start' : (nullX >= 88 ? ' is-end' : '');

  return `<div class="meta-wrap">
    <div class="meta-axis-head">
      <span></span>
      <div class="meta-axis-labels">
        <span>${escapeHtml(m.leftLabel || '')}</span>
        <span>${escapeHtml(m.rightLabel || '')}</span>
      </div>
      <span class="meta-axis-metric">${escapeHtml(m.metric || 'Effect (95% CI)')}</span>
    </div>
    <div class="meta-forest-list">${rowsHtml}</div>
    <div class="meta-ticks">
      <span></span>
      <div class="meta-ticks-bar">
        ${showStartTick ? `<span class="meta-tick-lbl is-start">${escapeHtml(fmtV(minV))}</span>` : ''}
        <span class="meta-tick-lbl is-null-lbl${nullEdgeCls}" style="left:${nullX.toFixed(1)}%">${escapeHtml(nullLabel)}</span>
        ${showEndTick ? `<span class="meta-tick-lbl is-end">${escapeHtml(fmtV(maxV))}</span>` : ''}
      </div>
      <span></span>
    </div>
    ${plainBoxHtml}
    <div class="meta-chips">
      <div class="meta-chip-group">${chips}</div>
      <span>${formatCohortFooter(q.total, cohort)}</span>
    </div>
  </div>`;
}

const openQuotes = new Set();
const expandedAllQuotes = new Set();

function ensureQuotesLoaded() {
  if (QUOTES_MAP) return Promise.resolve(QUOTES_MAP);
  if (!quotesPromise) {
    quotesPromise = fetch('quotes.json' + ASSET_V)
      .then(res => {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(map => {
        QUOTES_MAP = map;
        return QUOTES_MAP;
      })
      .catch(err => {
        console.error('Failed to load quotes.json:', err);
        quotesPromise = null;
        throw err;
      });
  }
  return quotesPromise;
}

function renderQuotesInner(quotes, qKey, isNonLikert = false) {
  if (!quotes || !quotes.length) return '<div class="open-meta">No individual quotes stored for this question.</div>';
  const showAll = expandedAllQuotes.has(qKey);

  function renderQuoteCard(q, forceNeutral = false) {
    let sideClass = 'neutral-side';
    if (!forceNeutral) {
      sideClass = (q.vote === 'Strongly Agree' || q.vote === 'Agree')
        ? 'agree-side'
        : (q.vote === 'Uncertain' ? 'uncertain-side' : 'other-side');
    }
    const parts = [escapeHtml(q.author)];
    if (q.affil) parts.push(escapeHtml(q.affil));
    if (q.vote) parts.push(escapeHtml(q.vote));
    return `<div class="quote-entry ${sideClass}">
      <div class="quote-text">"${escapeHtml(q.text)}"</div>
      <div class="quote-attr">${parts.join(' · ')}</div>
    </div>`;
  }

  let cols = '';
  let hiddenCount = 0;

  if (isNonLikert) {
    const visible = showAll ? quotes : quotes.slice(0, 6);
    hiddenCount = quotes.length - visible.length;
    const mid = Math.ceil(visible.length / 2);
    const left = visible.slice(0, mid);
    const right = visible.slice(mid);
    cols = `<div>${left.map(q => renderQuoteCard(q, true)).join('')}</div>`
      + (right.length ? `<div>${right.map(q => renderQuoteCard(q, true)).join('')}</div>` : '');
  } else {
    const agreeAll = quotes.filter(q => q.vote === 'Strongly Agree' || q.vote === 'Agree');
    const otherAll = quotes.filter(q => q.vote !== 'Strongly Agree' && q.vote !== 'Agree');
    const agreeQuotes = showAll ? agreeAll : agreeAll.slice(0, 3);
    const otherQuotes = showAll ? otherAll : otherAll.slice(0, 3);
    hiddenCount = (agreeAll.length - agreeQuotes.length) + (otherAll.length - otherQuotes.length);
    if (agreeQuotes.length) {
      cols += `<div><div class="quote-col-head">Agreeing perspectives (${agreeAll.length})</div>${agreeQuotes.map(q => renderQuoteCard(q, false)).join('')}</div>`;
    }
    if (otherQuotes.length) {
      cols += `<div><div class="quote-col-head">Disagreeing or uncertain (${otherAll.length})</div>${otherQuotes.map(q => renderQuoteCard(q, false)).join('')}</div>`;
    }
  }

  const toggleMore = hiddenCount > 0
    ? `<button type="button" class="show-all-quotes-btn" data-expand-quotes="${qKey}">Show all ${quotes.length} responses (+${hiddenCount} more)</button>`
    : (showAll && quotes.length > 6 ? `<button type="button" class="show-all-quotes-btn" data-collapse-quotes="${qKey}">Show fewer</button>` : '');

  return `<div class="quotes-columns">${cols}</div>${toggleMore}`;
}

function renderQuotes(q, qKey, isNonLikert = false) {
  const count = getQuoteCount(q);
  if (count <= 0) return '';
  const summaryLabel = isNonLikert ? `Expert responses (${count})` : `Expert quotes (${count})`;
  const isOpen = openQuotes.has(qKey);
  let inner = '';
  if (isOpen) {
    const qList = (QUOTES_MAP && QUOTES_MAP[qKey]) || q.quotes;
    inner = qList ? renderQuotesInner(qList, qKey, isNonLikert) : '<div class="open-meta" style="margin-top:0.5rem">Loading expert quotes…</div>';
  }
  return `<details class="quotes-details" data-qkey="${qKey}" data-nonlikert="${isNonLikert ? '1' : '0'}"${isOpen ? ' open' : ''}>
    <summary class="quotes-summary">${summaryLabel}</summary>
    <div class="quotes-body">${inner}</div>
  </details>`;
}

function shuffle(arr) {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

// Polls workspace state
let disciplineFilter = 'all';
let panelFilter = 'all';
let consensusFilter = 'all';
let searchTerm = '';
let sortMode = 'newest';
let quotesOnly = false;
let perPage = 30;
let showCount = 30;
let displayOrder = [];
let globalCollapseMode = 'expanded';
const cardCollapseOverrides = new Map();
const DATA_BY_SLUG = new Map();
let autoCollapsedForAll = false;
let renderGen = 0;
let searchDebounceTimer = null;
let lazyBodyObserver = null;

function rebuildDataIndex() {
  DATA_BY_SLUG.clear();
  for (let i = 0; i < DATA.length; i++) {
    const d = DATA[i];
    if (d && d._slug) DATA_BY_SLUG.set(d._slug, d);
  }
}

function ensureCardBodyRendered(art) {
  const bodyEl = art && art.querySelector('.poll-body');
  if (!bodyEl || bodyEl.dataset.bodyRendered === '1') return;
  const d = DATA_BY_SLUG.get(art.dataset.slug);
  if (!d) return;
  bodyEl.innerHTML = renderPollBody(d);
  bodyEl.dataset.bodyRendered = '1';
}

function resetLazyBodyObserver() {
  if (lazyBodyObserver) {
    lazyBodyObserver.disconnect();
    lazyBodyObserver = null;
  }
}

function getLazyBodyObserver() {
  if (typeof IntersectionObserver !== 'function') return null;
  if (!lazyBodyObserver) {
    lazyBodyObserver = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting && !entry.target.classList.contains('is-collapsed')) {
          ensureCardBodyRendered(entry.target);
          lazyBodyObserver.unobserve(entry.target);
        }
      });
    }, { rootMargin: '900px 0px' });
  }
  return lazyBodyObserver;
}

function observeExpandedLazyBodies(containerEl) {
  if (!containerEl) return;
  const rows = [...containerEl.querySelectorAll('.poll-row:not(.is-collapsed)')].filter(art => {
    const bodyEl = art.querySelector('.poll-body');
    return bodyEl && bodyEl.dataset.bodyRendered !== '1';
  });
  if (!rows.length) return;
  const obs = getLazyBodyObserver();
  if (!obs) {
    rows.forEach(art => ensureCardBodyRendered(art));
    return;
  }
  const vh = (typeof window !== 'undefined' && window.innerHeight) ? window.innerHeight : 900;
  const toHydrateNow = [];
  const toObserve = [];
  const hasRect = typeof rows[0].getBoundingClientRect === 'function';
  if (hasRect) {
    rows.forEach(art => {
      const r = art.getBoundingClientRect();
      if (r.bottom >= -900 && r.top <= vh + 900) toHydrateNow.push(art);
      else toObserve.push(art);
    });
  } else {
    rows.forEach((art, idx) => {
      if (idx < 25) toHydrateNow.push(art);
      else toObserve.push(art);
    });
  }
  toHydrateNow.forEach(art => ensureCardBodyRendered(art));
  toObserve.forEach(art => obs.observe(art));
}

function isCardCollapsed(d, highlightSlug, matchCount) {
  if (highlightSlug && d._slug === highlightSlug) return false;
  if (cardCollapseOverrides.has(d._slug)) return cardCollapseOverrides.get(d._slug);
  return globalCollapseMode === 'collapsed';
}

function syncToggleAllBtn() {
  const btn = document.getElementById('toggle-all-cards');
  if (!btn) return;
  const rows = document.querySelectorAll('#grid .poll-row');
  const allCollapsed = rows.length > 0 && [...rows].every(r => r.classList.contains('is-collapsed'));
  btn.textContent = allCollapsed ? 'Expand all' : 'Collapse all';
}

// Insights workspace state
let insightsDiscipline = 'all';
let insightsPanel = 'all';
let insightsBuilt = false;

function populateDisciplineSelect(selectEl, currentVal, countsOverride = null, totalOverride = null) {
  const counts = countsOverride || (() => {
    const c = {};
    DATA.forEach(d => {
      const disc = d.discipline || 'Economics';
      c[disc] = (c[disc] || 0) + 1;
    });
    return c;
  })();
  const total = totalOverride != null ? totalOverride : DATA.length;
  const ordered = [
    ...DISCIPLINE_ORDER.filter(k => counts[k]),
    ...Object.keys(counts).filter(k => !DISCIPLINE_ORDER.includes(k)).sort(),
  ];
  selectEl.innerHTML = `<option value="all">All disciplines (${total})</option>`
    + ordered.map(k => `<option value="${escapeHtml(k)}">${escapeHtml(k)} (${counts[k]})</option>`).join('');
  selectEl.value = (currentVal !== 'all' && counts[currentVal]) ? currentVal : 'all';
  return selectEl.value;
}

function populatePanelSelect(selectEl, selectedDiscipline, currentVal, useMeta = false) {
  let counts = {};
  let total = 0;
  if (useMeta && ARCHIVE_META) {
    if (selectedDiscipline === 'all') {
      counts = ARCHIVE_META.allPanelCounts || {};
      total = ARCHIVE_META.totalSurveys || DATA.length;
    } else {
      counts = (ARCHIVE_META.panelCountsByDiscipline && ARCHIVE_META.panelCountsByDiscipline[selectedDiscipline]) || {};
      total = (ARCHIVE_META.disciplineCounts && ARCHIVE_META.disciplineCounts[selectedDiscipline]) || 0;
    }
  } else {
    const subset = selectedDiscipline === 'all'
      ? DATA
      : DATA.filter(d => (d.discipline || 'Economics') === selectedDiscipline);
    total = subset.length;
    subset.forEach(d => { counts[d.panel] = (counts[d.panel] || 0) + 1; });
  }
  const panels = Object.keys(counts).sort((a, b) => counts[b] - counts[a] || a.localeCompare(b));
  selectEl.innerHTML = `<option value="all">All panels (${total})</option>`
    + panels.map(p => {
      const lbl = PANEL_LABELS[p] || p;
      return `<option value="${escapeHtml(p)}">${escapeHtml(lbl)} (${counts[p]})</option>`;
    }).join('');
  selectEl.value = (currentVal !== 'all' && counts[currentVal]) ? currentVal : 'all';
  return selectEl.value;
}

function applySort() {
  if (sortMode === 'newest') displayOrder.sort((a, b) => parseDate(DATA[b].date) - parseDate(DATA[a].date));
  else if (sortMode === 'oldest') displayOrder.sort((a, b) => parseDate(DATA[a].date) - parseDate(DATA[b].date));
  else if (sortMode === 'random') displayOrder = shuffle(displayOrder);
}

function buildSearchMatchers(rawQuery) {
  const q = rawQuery.trim();
  if (!q) return [];
  const tokens = [];
  const phraseRx = /"([^"]+)"|(\S+)/g;
  let m;
  while ((m = phraseRx.exec(q)) !== null) {
    if (m[1]) tokens.push({ exact: true, val: m[1].trim().toLowerCase() });
    else if (m[2]) tokens.push({ exact: false, val: m[2].trim().toLowerCase() });
  }
  return tokens.filter(t => t.val.length > 0).map(t => {
    const esc = t.val.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    if (/^p(?:!=|=\?|≠|=)np$/i.test(t.val)) return /\bp\s*(?:!=|=\?|≠|=|vs\.?)\s*np\b/i;
    if (t.val === 'ai' || t.val === 'a.i.') return /\b(?:ai|a\.i\.)(?=\b|\s|$|[.,;:!?)'"])/i;
    if (t.val === 'us' || t.val === 'u.s.') return /\b(?:us|u\.s\.)(?=\b|\s|$|[.,;:!?)'"])/i;
    if (t.val === 'eu' || t.val === 'e.u.') return /\b(?:eu|e\.u\.)(?=\b|\s|$|[.,;:!?)'"])/i;
    if (t.val === 'uk' || t.val === 'u.k.') return /\b(?:uk|u\.k\.)(?=\b|\s|$|[.,;:!?)'"])/i;
    if (t.exact || t.val.length <= 4) {
      return new RegExp(`\\b${esc}\\b`, 'i');
    }
    return new RegExp(`\\b${esc}`, 'i');
  });
}

function getFiltered() {
  const matchers = buildSearchMatchers(searchTerm);
  return displayOrder.map(i => DATA[i]).filter(d => {
    const disc = d.discipline || 'Economics';
    if (disciplineFilter !== 'all' && disc !== disciplineFilter) return false;
    if (panelFilter !== 'all' && d.panel !== panelFilter) return false;
    if (quotesOnly && !d.questions.some(q => getQuoteCount(q) > 0)) return false;
    if (consensusFilter !== 'all') {
      if (consensusFilter === 'meta') {
        const st = d.sourceType || PANEL_SOURCE_TYPES[d.panel] || 'academic';
        if (st !== 'meta' && !d.questions.some(q => q.type === 'meta')) return false;
      } else if (consensusFilter === 'evidence') {
        if (!d.questions.some(q => q.type === 'evidence')) return false;
      } else if (consensusFilter === 'practitioner') {
        if ((d.sourceType || PANEL_SOURCE_TYPES[d.panel] || 'academic') !== 'practitioner') return false;
      } else if (consensusFilter === 'reversal') {
        if (!d.consensusShift) return false;
      } else if (consensusFilter === 'nonlikert') {
        const ok = d.questions.some(q => q.type === 'categorical' || q.type === 'open' || q.type === 'rating' || q.type === 'evidence' || q.type === 'meta' || (q.options && q.options.length));
        if (!ok) return false;
      } else {
        const ok = d.questions.some(q => {
          const maj = q.consensus ? q.consensus.maj : (q.proviso ? computeProvisoMaj(q.proviso) : (q.rating ? q.rating.maj : null));
          return maj && majBucket(maj) === consensusFilter;
        });
        if (!ok) return false;
      }
    }
    if (matchers.length) {
      const searchableText = [
        d.title,
        disc,
        d.panel,
        d.cohort || '',
        d.source || '',
        (d.topics || []).join(' '),
        ...d.questions.map(q => (q.label || '') + ' ' + (q.text || '') + ' ' + (q.plainQ || '') + ' ' + (q.plainSummary || '') + ' ' + (q.evidence ? q.evidence.metric + ' ' + q.evidence.summary : '')),
        ...d.questions.flatMap(q => (q.options || []).map(o => o.label)),
        ...d.questions.flatMap(q => (q.rating && Array.isArray(q.rating.groups)) ? q.rating.groups.map(g => g.label || g.group || '') : []),
        ...d.questions.map(q => q.meta ? ((q.meta.verdict || '') + ' ' + (q.meta.metric || '') + ' ' + (q.meta.plainSummary || '') + ' ' + (q.meta.rows || []).map(r => r.label).join(' ')) : ''),
      ].join(' ');
      if (!matchers.every(rx => rx.test(searchableText))) return false;
    }
    return true;
  });
}

function isDefaultUnfiltered() {
  return !fullDataLoaded && !searchTerm && disciplineFilter === 'all' && panelFilter === 'all'
    && consensusFilter === 'all' && sortMode === 'newest' && !quotesOnly && ARCHIVE_META;
}

function renderPollBody(d) {
  return d.questions.map((q, qIdx) => {
    const cohort = getCohort(q, d);
    if (q.type === 'meta' && q.meta) {
      const m = q.meta;
      const vCls = VERDICT_CLASS[m.tone === 'strong-agree' ? 'Strong Agree' : m.tone === 'agree' ? 'Agree' : m.tone === 'disagree' ? 'Disagree' : 'Mixed'] || 'verdict-categorical';
      return `<div class="question-item">
        <div class="q-head">
          <span class="q-label">${escapeHtml(q.label || 'Meta-analysis')}</span>
          <span class="verdict ${vCls}">${escapeHtml(m.verdict || 'Meta-Analysis')}</span>
        </div>
        <div class="q-statement">${escapeHtml(q.text || '')}</div>
        ${renderMeta(q, cohort, d)}
        ${renderQuotes(q, `${d._slug}-${qIdx}`, true)}
      </div>`;
    }
    if (q.type === 'evidence' && q.evidence) {
      const ev = q.evidence;
      const vCls = VERDICT_CLASS[ev.tone === 'strong-agree' ? 'Strong Agree' : ev.tone === 'agree' ? 'Agree' : ev.tone === 'disagree' ? 'Disagree' : 'Mixed'] || 'verdict-categorical';
      return `<div class="question-item">
        <div class="q-head">
          <span class="q-label">${escapeHtml(q.label || 'Empirical evaluation')}</span>
          <span class="verdict ${vCls}">${escapeHtml(ev.verdict || (ev.metric + ': ' + ev.scoreText))}</span>
        </div>
        <div class="q-statement">${escapeHtml(q.text || '')}</div>
        ${renderEvidence(q, cohort, d)}
        ${renderQuotes(q, `${d._slug}-${qIdx}`, true)}
      </div>`;
    }
    if (q.type === 'proviso' && q.proviso) {
      const verdict = computeProvisoMaj(q.proviso);
      const vCls = VERDICT_CLASS[verdict] || 'verdict-mixed';
      return `<div class="question-item">
        <div class="q-head">
          <span class="q-label">${escapeHtml(q.label || 'Proposition')}</span>
          <span class="verdict ${vCls}">${escapeHtml(verdict)}</span>
        </div>
        <div class="q-statement">${escapeHtml(q.text || 'Question text unavailable')}</div>
        ${renderProviso(q, cohort)}
        ${renderPlainExplainer(q, d, cohort)}
        ${renderQuotes(q, `${d._slug}-${qIdx}`, false)}
      </div>`;
    }
    if (q.type === 'rating' && q.rating) {
      const rMax = q.rating.max != null ? q.rating.max : 5;
      const rMeta = classifyRating(q.rating);
      const scoreDisp = rMeta.isPct
        ? `${fmtScore(q.rating.mean, rMax)}%`
        : `${fmtScore(q.rating.mean, rMax)}/${fmtScore(rMax, rMax)}`;
      const verdict = (q.rating.badgeLabel || q.rating.rankScale)
        ? (q.rating.badgeLabel || `Mean ${scoreDisp}`)
        : rMeta.kind === 'bipolar-agree'
        ? `${q.rating.maj || 'Mixed'} (${scoreDisp})`
        : rMeta.kind === 'bipolar-falseness'
        ? `${q.rating.maj || 'Disagree'} (${scoreDisp} false)`
        : `Mean ${scoreDisp}`;
      const vCls = (q.rating.badgeLabel || q.rating.rankScale)
        ? 'verdict-categorical'
        : (rMeta.kind === 'bipolar-agree' || rMeta.kind === 'bipolar-falseness')
        ? (VERDICT_CLASS[q.rating.maj] || 'verdict-mixed')
        : 'verdict-categorical';
      return `<div class="question-item">
        <div class="q-head">
          <span class="q-label">${escapeHtml(q.label || 'Proposition')}</span>
          <span class="verdict ${vCls}">${escapeHtml(verdict)}</span>
        </div>
        <div class="q-statement">${escapeHtml(q.text || 'Question text unavailable')}</div>
        ${renderRating(q, cohort)}
        ${renderPlainExplainer(q, d, cohort)}
        ${renderQuotes(q, `${d._slug}-${qIdx}`, true)}
      </div>`;
    }
    const isCat = q.type === 'categorical' || (q.options && q.options.length > 0);
    const isOpen = q.type === 'open' && !isCat && !q.consensus;
    if (isCat) {
      const pair = getSharePair(q);
      let verdictText;
      let vCls = 'verdict-categorical';
      if (pair) {
        const verb = /^support/i.test(pair.pos.label) ? 'supportive' : 'agree';
        verdictText = `${pair.pos.pct}% ${verb}`;
        vCls = pair.pos.pct >= 70 ? 'verdict-strong-agree' : (pair.pos.pct >= 50 ? 'verdict-agree' : 'verdict-na');
      } else {
        const opts = q.options || [];
        const maxPct = opts.length ? Math.max(...opts.map(o => Number(o.pct) || 0)) : 0;
        const tiedCount = opts.filter(o => (Number(o.pct) || 0) === maxPct).length;
        const topLbl = opts[0] ? opts[0].label : 'Multi-choice';
        const shortTop = topLbl.length > 42 ? topLbl.slice(0, 42) + '...' : topLbl;
        if (q.batteryLabel) {
          verdictText = (tiedCount >= 2 && maxPct > 0)
            ? `${q.batteryLabel} · ${tiedCount} tied at ${maxPct}%`
            : `${q.batteryLabel} · Top: ${maxPct}%`;
        } else if (q.multiSelect && tiedCount >= 2 && maxPct > 0) {
          verdictText = `Multi-select · ${tiedCount} tied at ${maxPct}%`;
        } else {
          verdictText = q.multiSelect ? `Multi-select · Top: ${shortTop}` : `Top choice: ${shortTop}`;
        }
      }
      return `<div class="question-item">
        <div class="q-head">
          <span class="q-label">${escapeHtml(q.label || 'Policy choice')}</span>
          <span class="verdict ${vCls}">${escapeHtml(verdictText)}</span>
        </div>
        <div class="q-statement">${escapeHtml(q.text || 'Question text unavailable')}</div>
        ${renderCategorical(q, cohort)}
        ${renderPlainExplainer(q, d, cohort)}
        ${renderQuotes(q, `${d._slug}-${qIdx}`, true)}
      </div>`;
    }
    if (isOpen) {
      return `<div class="question-item">
        <div class="q-head">
          <span class="q-label">${escapeHtml(q.label || 'Open-ended panel entry')}</span>
          <span class="verdict verdict-open">${formatCohortFooter(q.total || getQuoteCount(q), cohort)}</span>
        </div>
        <div class="q-statement">${escapeHtml(q.text || 'Question text unavailable')}</div>
        ${renderPlainExplainer(q, d, cohort)}
        ${renderQuotes(q, `${d._slug}-${qIdx}`, true)}
      </div>`;
    }
    const stats = q.consensus;
    const verdict = stats ? stats.maj : 'N/A';
    const vCls = VERDICT_CLASS[verdict] || 'verdict-mixed';
    return `<div class="question-item">
      <div class="q-head">
        <span class="q-label">${escapeHtml(q.label || 'Statement')}</span>
        <span class="verdict ${vCls}">${escapeHtml(verdict)}</span>
      </div>
      <div class="q-statement">${escapeHtml(q.text || 'Question text unavailable')}</div>
      ${renderBar(stats, stats ? stats.total : 0, cohort)}
      ${renderPlainExplainer(q, d, cohort)}
      ${renderQuotes(q, `${d._slug}-${qIdx}`, false)}
    </div>`;
  }).join('');
}

function renderPollCard(d, highlightSlug, matchCount, eagerBody = true) {
  const wa = 'https://web.archive.org/web/' + encodeURIComponent(d.url);
  const disc = d.discipline || 'Economics';
  const topicsStr = (d.topics && d.topics.length) ? ' · ' + d.topics.slice(0, 2).join(', ') : '';
  const st = d.sourceType || PANEL_SOURCE_TYPES[d.panel] || 'academic';
  const stLabel = SOURCE_TYPE_LABELS[st] || 'Academic panel';
  const qCount = d.questions.length;
  const collapsed = isCardCollapsed(d, highlightSlug, matchCount);
  const shouldRenderBody = !collapsed && eagerBody;
  return `<article class="poll-row${highlightSlug === d._slug ? ' highlighted' : ''}${collapsed ? ' is-collapsed' : ''}" id="${d._slug}" data-slug="${d._slug}" data-qcount="${qCount}">
    <div class="poll-header is-clickable">
      <div class="poll-header-main">
        <h2 class="poll-title"><a href="${d.url}" target="_blank" rel="noopener">${escapeHtml(d.title)}</a></h2>
        <div class="poll-meta"><span class="panel-name">${escapeHtml(d.panel)}</span> · ${escapeHtml(disc)} · ${escapeHtml(d.date || 'Date unavailable')}${escapeHtml(topicsStr)}</div>
      </div>
      <button type="button" class="card-toggle-btn" data-toggle-card="${d._slug}" aria-expanded="${!collapsed}" aria-controls="body-${d._slug}">
        <span class="card-toggle-text">${collapsed ? 'Expand' : 'Collapse'} (${qCount}q)</span>
        <span class="card-chevron" aria-hidden="true">▾</span>
      </button>
    </div>
    <div class="poll-links">
      <a href="${d.url}" target="_blank" rel="noopener">Source (${escapeHtml(d.source || 'Panel')})</a>
      <a href="${wa}" target="_blank" rel="noopener">Web Archive</a>
      <button type="button" class="copy-link-btn" data-slug="${d._slug}">Copy link</button>
      <span class="source-pill ${st}">${escapeHtml(stLabel)}</span>
      ${d.consensusShift ? '<span class="source-pill shift">Consensus shift</span>' : ''}
    </div>
    <div class="poll-body" id="body-${d._slug}"${shouldRenderBody ? ' data-body-rendered="1"' : ''}>${shouldRenderBody ? renderPollBody(d) : ''}</div>
  </article>`;
}

function renderPolls(highlightSlug = '') {
  if (!dataLoaded) return;
  const myGen = ++renderGen;
  resetLazyBodyObserver();
  const items = getFiltered();
  if (highlightSlug) {
    const idx = items.findIndex(d => d._slug === highlightSlug);
    if (idx >= showCount) showCount = idx + 1;
  }
  const showing = items.slice(0, showCount);
  showing.forEach(d => { if (d && d._slug) DATA_BY_SLUG.set(d._slug, d); });
  const totalCount = isDefaultUnfiltered() ? ARCHIVE_META.totalSurveys : items.length;
  const quotesCount = isDefaultUnfiltered()
    ? ARCHIVE_META.quotesSurveyCount
    : items.filter(d => d.questions.some(q => getQuoteCount(q) > 0)).length;
  if (!fullDataLoaded && perPage >= 9999) {
    document.getElementById('result-count').textContent =
      `Loading all ${totalCount.toLocaleString()} matching entries…`;
  } else {
    document.getElementById('result-count').textContent =
      `Showing ${showing.length.toLocaleString()} of ${totalCount.toLocaleString()} matching entries (${quotesCount.toLocaleString()} with expert quotes)`;
  }

  const grid = document.getElementById('grid');
  if (!showing.length) {
    grid.innerHTML = '<div class="empty-state">No entries match the current filters. Try clearing your search or discipline/panel filter.</div>';
    document.getElementById('load-more').style.display = 'none';
    syncToggleAllBtn();
    return;
  }

  document.getElementById('load-more').style.display = (perPage >= 9999 || showCount >= totalCount) ? 'none' : 'block';

  if (showing.length <= 60 || typeof requestAnimationFrame !== 'function') {
    grid.innerHTML = showing.map(d => renderPollCard(d, highlightSlug, items.length, true)).join('');
    syncToggleAllBtn();
    return;
  }

  const FIRST_BATCH = 60;
  const CHUNK_SIZE = 120;
  const eagerInitial = globalCollapseMode !== 'collapsed';
  grid.innerHTML = showing.slice(0, FIRST_BATCH).map((d, idx) =>
    renderPollCard(d, highlightSlug, items.length, (eagerInitial && idx < 25) || (highlightSlug && d._slug === highlightSlug))
  ).join('');
  syncToggleAllBtn();
  if (eagerInitial) observeExpandedLazyBodies(grid);

  let offset = FIRST_BATCH;
  function appendChunk() {
    if (myGen !== renderGen) return;
    const batch = showing.slice(offset, offset + CHUNK_SIZE);
    if (!batch.length) {
      syncToggleAllBtn();
      return;
    }
    grid.insertAdjacentHTML('beforeend', batch.map(d =>
      renderPollCard(d, highlightSlug, items.length, Boolean(highlightSlug && d._slug === highlightSlug))
    ).join(''));
    if (globalCollapseMode !== 'collapsed') observeExpandedLazyBodies(grid);
    offset += CHUNK_SIZE;
    if (offset < showing.length) {
      requestAnimationFrame(appendChunk);
    } else {
      syncToggleAllBtn();
    }
  }
  requestAnimationFrame(appendChunk);
}

// Navigation
function activatePage(pageId) {
  document.querySelectorAll('.nav-link').forEach(btn => btn.classList.toggle('active', btn.dataset.page === pageId));
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('active', p.id === 'page-' + pageId));
  if (pageId === 'insights' && fullDataLoaded && !insightsBuilt) buildInsights();
}

document.querySelectorAll('.nav-link').forEach(btn => {
  btn.addEventListener('click', () => activatePage(btn.dataset.page));
});

document.getElementById('brand-home').addEventListener('click', e => {
  e.preventDefault();
  activatePage('polls');
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

document.getElementById('grid').addEventListener('toggle', e => {
  const det = e.target;
  if (det && det.matches && det.matches('details.quotes-details') && det.dataset.qkey) {
    const qKey = det.dataset.qkey;
    const isNonLikert = det.dataset.nonlikert === '1';
    if (det.open) {
      openQuotes.add(qKey);
      const body = det.querySelector('.quotes-body');
      if (body && !body.dataset.populated) {
        if (QUOTES_MAP) {
          body.innerHTML = renderQuotesInner(QUOTES_MAP[qKey] || [], qKey, isNonLikert);
          body.dataset.populated = '1';
        } else {
          body.innerHTML = '<div class="open-meta" style="margin-top:0.5rem">Loading expert quotes…</div>';
          ensureQuotesLoaded().then(map => {
            if (openQuotes.has(qKey)) {
              body.innerHTML = renderQuotesInner(map[qKey] || [], qKey, isNonLikert);
              body.dataset.populated = '1';
            }
          }).catch(() => {
            body.innerHTML = '<div class="open-meta" style="margin-top:0.5rem">Could not load expert quotes.</div>';
          });
        }
      }
    } else {
      openQuotes.delete(qKey);
    }
  }
}, true);

document.getElementById('grid').addEventListener('click', e => {
  const cardToggle = e.target.closest('.card-toggle-btn');
  const headerClick = !cardToggle && !e.target.closest('a, button') ? e.target.closest('.poll-header.is-clickable') : null;
  if (cardToggle || headerClick) {
    const art = (cardToggle || headerClick).closest('.poll-row');
    if (art && art.dataset.slug) {
      const nextCollapsed = !art.classList.contains('is-collapsed');
      if (!nextCollapsed) ensureCardBodyRendered(art);
      art.classList.toggle('is-collapsed', nextCollapsed);
      cardCollapseOverrides.set(art.dataset.slug, nextCollapsed);
      const tBtn = art.querySelector('.card-toggle-btn');
      if (tBtn) {
        tBtn.setAttribute('aria-expanded', String(!nextCollapsed));
        const dRef = DATA_BY_SLUG.get(art.dataset.slug);
        const qLen = parseInt(art.dataset.qcount || '0', 10) || (dRef ? dRef.questions.length : 0);
        const txtEl = tBtn.querySelector('.card-toggle-text');
        if (txtEl) txtEl.textContent = `${nextCollapsed ? 'Expand' : 'Collapse'} (${qLen}q)`;
      }
      syncToggleAllBtn();
    }
    return;
  }
  const expandBtn = e.target.closest('[data-expand-quotes]');
  if (expandBtn) {
    const key = expandBtn.dataset.expandQuotes;
    openQuotes.add(key);
    expandedAllQuotes.add(key);
    const det = expandBtn.closest('details.quotes-details');
    const body = det && det.querySelector('.quotes-body');
    if (det && body && QUOTES_MAP) {
      body.innerHTML = renderQuotesInner(QUOTES_MAP[key] || [], key, det.dataset.nonlikert === '1');
      body.dataset.populated = '1';
    } else {
      renderPolls();
    }
    return;
  }
  const collapseBtn = e.target.closest('[data-collapse-quotes]');
  if (collapseBtn) {
    const key = collapseBtn.dataset.collapseQuotes;
    openQuotes.add(key);
    expandedAllQuotes.delete(key);
    const det = collapseBtn.closest('details.quotes-details');
    const body = det && det.querySelector('.quotes-body');
    if (det && body && QUOTES_MAP) {
      body.innerHTML = renderQuotesInner(QUOTES_MAP[key] || [], key, det.dataset.nonlikert === '1');
      body.dataset.populated = '1';
    } else {
      renderPolls();
    }
    return;
  }
  const btn = e.target.closest('.copy-link-btn');
  if (!btn) return;
  const slug = btn.dataset.slug;
  const link = `${location.origin}${location.pathname}#${slug}`;
  history.replaceState(null, '', '#' + slug);
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(link).then(() => {
      btn.textContent = 'Copied';
      setTimeout(() => { btn.textContent = 'Copy link'; }, 1400);
    }).catch(() => {});
  }
});

document.getElementById('search').addEventListener('input', e => {
  userInteracted = true;
  searchTerm = e.target.value;
  showCount = perPage;
  clearTimeout(searchDebounceTimer);
  searchDebounceTimer = setTimeout(() => { renderPolls(); }, 120);
});
document.getElementById('discipline-select').addEventListener('change', e => {
  userInteracted = true;
  disciplineFilter = e.target.value;
  panelFilter = populatePanelSelect(document.getElementById('panel-select'), disciplineFilter, panelFilter, !fullDataLoaded);
  showCount = perPage;
  renderPolls();
});
document.getElementById('panel-select').addEventListener('change', e => {
  userInteracted = true;
  panelFilter = e.target.value; showCount = perPage; renderPolls();
});
document.getElementById('consensus-select').addEventListener('change', e => {
  userInteracted = true;
  consensusFilter = e.target.value; showCount = perPage; renderPolls();
});
document.getElementById('sort-select').addEventListener('change', e => {
  userInteracted = true;
  sortMode = e.target.value; applySort(); showCount = perPage; renderPolls();
});
document.getElementById('per-page').addEventListener('change', e => {
  userInteracted = true;
  const prevPerPage = perPage;
  perPage = parseInt(e.target.value, 10);
  showCount = perPage;
  if (perPage >= 9999 && prevPerPage < 9999) {
    if (globalCollapseMode !== 'collapsed') {
      autoCollapsedForAll = true;
      globalCollapseMode = 'collapsed';
      cardCollapseOverrides.clear();
    }
  } else if (perPage < 9999 && prevPerPage >= 9999 && autoCollapsedForAll) {
    autoCollapsedForAll = false;
    globalCollapseMode = 'expanded';
    cardCollapseOverrides.clear();
  }
  renderPolls();
});
document.getElementById('quotes-only').addEventListener('change', e => {
  userInteracted = true;
  quotesOnly = e.target.checked; showCount = perPage; renderPolls();
});
document.getElementById('toggle-plain-notes').addEventListener('click', () => {
  const hidden = document.body.classList.toggle('hide-plain-notes');
  const btn = document.getElementById('toggle-plain-notes');
  btn.textContent = hidden ? 'Plain English: Off' : 'Plain English: On';
  btn.setAttribute('aria-pressed', String(!hidden));
  btn.classList.toggle('is-on', !hidden);
});
document.getElementById('toggle-all-cards').addEventListener('click', () => {
  const rows = document.querySelectorAll('#grid .poll-row');
  const allCollapsed = rows.length > 0 && [...rows].every(r => r.classList.contains('is-collapsed'));
  const nextCollapsed = !allCollapsed;
  autoCollapsedForAll = false;
  globalCollapseMode = nextCollapsed ? 'collapsed' : 'expanded';
  cardCollapseOverrides.clear();
  if (nextCollapsed) resetLazyBodyObserver();
  rows.forEach(art => {
    art.classList.toggle('is-collapsed', nextCollapsed);
    const tBtn = art.querySelector('.card-toggle-btn');
    if (tBtn) {
      tBtn.setAttribute('aria-expanded', String(!nextCollapsed));
      const dRef = DATA_BY_SLUG.get(art.dataset.slug);
      const qLen = parseInt(art.dataset.qcount || '0', 10) || (dRef ? dRef.questions.length : 0);
      const txtEl = tBtn.querySelector('.card-toggle-text');
      if (txtEl) txtEl.textContent = `${nextCollapsed ? 'Expand' : 'Collapse'} (${qLen}q)`;
    }
  });
  if (!nextCollapsed) {
    if (rows.length <= 60 || typeof IntersectionObserver !== 'function') {
      rows.forEach(art => ensureCardBodyRendered(art));
    } else {
      observeExpandedLazyBodies(document.getElementById('grid'));
    }
  }
  syncToggleAllBtn();
});
document.getElementById('load-more').addEventListener('click', () => {
  userInteracted = true;
  showCount += perPage; renderPolls();
});

// ==================== INSIGHTS (WITH LIVE DISCIPLINE & PANEL FILTERS) ====================
function buildInsights() {
  if (!fullDataLoaded) return;
  insightsBuilt = true;

  const matchingSurveys = DATA.filter(d => {
    const disc = d.discipline || 'Economics';
    if (insightsDiscipline !== 'all' && disc !== insightsDiscipline) return false;
    if (insightsPanel !== 'all' && d.panel !== insightsPanel) return false;
    return true;
  });

  const allQ = [];
  matchingSurveys.forEach(d => {
    const disc = d.discipline || 'Economics';
    d.questions.forEach(q => {
      const cohort = getCohort(q, d);
      if (q.consensus) {
        const c = q.consensus;
        const active = (c.total || 0) - (c.dna || 0) - (c.no || 0);
        if (active <= 0) return;
        const agPct = 100 * ((c.sa || 0) + (c.a || 0)) / active;
        const dgPct = 100 * ((c.sd || 0) + (c.d || 0)) / active;
        const uPct = 100 * (c.u || 0) / active;
        allQ.push({
          kind: 'consensus', qRef: q, cohort,
          title: d.title, url: d.url, date: d.date, panel: d.panel, discipline: disc, slug: d._slug,
          label: q.label, text: q.text, maj: c.maj,
          agPct, dgPct, uPct, hasUncertainty: true,
        });
      } else if (q.type === 'proviso' && q.proviso) {
        const p = q.proviso;
        const agPct = (p.p_a || 0) + (p.p_ap || 0);
        const dgPct = p.p_d || 0;
        if (agPct + dgPct <= 0) return;
        allQ.push({
          kind: 'proviso', qRef: q, cohort,
          title: d.title, url: d.url, date: d.date, panel: d.panel, discipline: disc, slug: d._slug,
          label: q.label, text: q.text, maj: computeProvisoMaj(p),
          agPct, dgPct, uPct: 0, hasUncertainty: false,
        });
      } else if (q.type === 'rating' && q.rating) {
        const r = q.rating;
        const rKind = classifyRating(r).kind;
        if (rKind !== 'bipolar-agree' && rKind !== 'bipolar-falseness') return;
        const min = r.min != null ? r.min : 1;
        const max = r.max != null ? r.max : 5;
        const normPct = Math.max(0, Math.min(100, 100 * (r.mean - min) / (max - min)));
        const isFalseness = rKind === 'bipolar-falseness';
        allQ.push({
          kind: 'rating', rKind, qRef: q, cohort,
          title: d.title, url: d.url, date: d.date, panel: d.panel, discipline: disc, slug: d._slug,
          label: q.label, text: q.text, maj: r.maj || 'Mixed',
          agPct: isFalseness ? (100 - normPct) : normPct,
          dgPct: isFalseness ? normPct : (100 - normPct),
          uPct: 0, hasUncertainty: false,
        });
      }
    });
  });

  document.getElementById('insights-filter-summary').textContent =
    `Analyzing ${allQ.length.toLocaleString()} directional propositions across ${matchingSurveys.length.toLocaleString()} entries`;

  const counts = {};
  ['Strong Agree', 'Agree', 'Lean Agree', 'Lean Disagree', 'Disagree', 'Strong Disagree', 'Uncertain', 'Mixed', 'N/A'].forEach(k => { counts[k] = 0; });
  allQ.forEach(q => { counts[q.maj] = (counts[q.maj] || 0) + 1; });

  const totalAgree = counts['Strong Agree'] + counts['Agree'] + counts['Lean Agree'];
  const totalDisagree = counts['Strong Disagree'] + counts['Disagree'] + counts['Lean Disagree'];

  const topAgree = [...allQ].sort((a, b) => b.agPct - a.agPct);
  const topDisagree = [...allQ].sort((a, b) => b.dgPct - a.dgPct);
  const topPolarized = [...allQ].filter(q => q.agPct > 15 && q.dgPct > 15)
    .sort((a, b) => Math.abs(a.agPct - a.dgPct) - Math.abs(b.agPct - b.dgPct));
  const topUncertain = [...allQ].filter(q => q.hasUncertainty && q.uPct > 0)
    .sort((a, b) => b.uPct - a.uPct);

  const sectionState = { agree: 10, disagree: 10, polarized: 10, uncertain: 10 };

  function renderInsightViz(item) {
    if (item.kind === 'proviso') return renderProviso(item.qRef, item.cohort);
    if (item.kind === 'rating') return renderRating(item.qRef, item.cohort);
    return renderBar(item.qRef.consensus, item.qRef.consensus.total, item.cohort);
  }

  function renderInsightRow(q, summaryText, vCls) {
    return `<div class="poll-row">
      <div class="poll-header">
        <h3 class="poll-title"><a href="${q.url}" target="_blank" rel="noopener">${escapeHtml(q.title)}${q.label ? ': ' + escapeHtml(q.label) : ''}</a></h3>
        <div class="poll-meta">
          <span class="verdict ${vCls}">${escapeHtml(summaryText)}</span>
          <span>· <span class="panel-name">${escapeHtml(q.panel)}</span> · ${escapeHtml(q.discipline)} · ${escapeHtml(q.date || '')}</span>
        </div>
      </div>
      <div class="q-statement">${escapeHtml(q.text || '')}</div>
      ${renderInsightViz(q)}
    </div>`;
  }

  function renderSection(id, items, labelFn, clsFn) {
    const el = document.getElementById('section-' + id);
    const btn = document.getElementById('btn-' + id);
    if (!items.length) {
      el.innerHTML = '<div class="empty-state">No propositions in this category for the selected filter.</div>';
      btn.style.display = 'none';
      return;
    }
    const showing = items.slice(0, sectionState[id]);
    el.innerHTML = showing.map(q => renderInsightRow(q, labelFn(q), clsFn(q))).join('');
    if (sectionState[id] < items.length) {
      btn.style.display = 'block';
      btn.textContent = `Load more (${showing.length} of ${items.length})`;
    } else {
      btn.style.display = 'none';
    }
  }

  document.getElementById('insights-content').innerHTML = `
    <div class="methodology">
      <strong>Methodology:</strong> Consensus tiers follow Delphi conventions (70% for strong consensus, 50% for standard majority, and 40% with a 20-point margin for lean). Percentages exclude "No opinion" and "Did not answer" so figures reflect experts who took a substantive position; 3-point proviso surveys combine unconditional and with-proviso agreement, and mean rating scales normalize scores across their scale range.
    </div>

    <div class="metrics-strip">
      <div class="metric-cell"><div class="metric-num" style="color:var(--a)">${totalAgree}</div><div class="metric-lbl">Agreement questions</div></div>
      <div class="metric-cell"><div class="metric-num" style="color:var(--d)">${totalDisagree}</div><div class="metric-lbl">Disagreement questions</div></div>
      <div class="metric-cell"><div class="metric-num" style="color:var(--u)">${counts['Uncertain']}</div><div class="metric-lbl">Uncertain questions</div></div>
      <div class="metric-cell"><div class="metric-num">${counts['Mixed']}</div><div class="metric-lbl">Mixed or divided</div></div>
    </div>

    <div class="section-block">
      <h2 class="section-heading">Strongest agreement</h2>
      <p class="section-desc">Propositions where vetted experts reach the broadest positive consensus.</p>
      <div class="sheet" id="section-agree"></div>
      <button type="button" class="primary-btn" id="btn-agree">Load more</button>
    </div>

    <div class="section-block">
      <h2 class="section-heading">Strongest disagreement</h2>
      <p class="section-desc">Propositions experts reject most decisively.</p>
      <div class="sheet" id="section-disagree"></div>
      <button type="button" class="primary-btn" id="btn-disagree">Load more</button>
    </div>

    <div class="section-block">
      <h2 class="section-heading">Most polarized</h2>
      <p class="section-desc">Questions with the narrowest split between substantial agreement and disagreement.</p>
      <div class="sheet" id="section-polarized"></div>
      <button type="button" class="primary-btn" id="btn-polarized">Load more</button>
    </div>

    <div class="section-block">
      <h2 class="section-heading">Most uncertain</h2>
      <p class="section-desc">Questions where experts most frequently answer uncertain, inconclusive, or neutral.</p>
      <div class="sheet" id="section-uncertain"></div>
      <button type="button" class="primary-btn" id="btn-uncertain">Load more</button>
    </div>
  `;

  const agreeLbl = q => q.kind === 'rating'
    ? `Mean ${fmtScore(q.qRef.rating.mean, q.qRef.rating.max || 5)}/${fmtScore(q.qRef.rating.max || 5, q.qRef.rating.max || 5)}${q.rKind === 'bipolar-falseness' ? ' false' : ''} (${q.maj})`
    : `${Math.round(q.agPct)}% agree (${q.maj})`;
  const disagreeLbl = q => q.kind === 'rating'
    ? `Mean ${fmtScore(q.qRef.rating.mean, q.qRef.rating.max || 5)}/${fmtScore(q.qRef.rating.max || 5, q.qRef.rating.max || 5)}${q.rKind === 'bipolar-falseness' ? ' false' : ''} (${q.maj})`
    : `${Math.round(q.dgPct)}% disagree (${q.maj})`;
  const polLbl = q => q.kind === 'rating'
    ? `Mean ${fmtScore(q.qRef.rating.mean, q.qRef.rating.max || 5)}/${fmtScore(q.qRef.rating.max || 5, q.qRef.rating.max || 5)} (Near midpoint)`
    : `${Math.round(q.agPct)}% agree / ${Math.round(q.dgPct)}% disagree`;

  renderSection('agree', topAgree, agreeLbl, () => 'verdict-strong-agree');
  renderSection('disagree', topDisagree, disagreeLbl, () => 'verdict-strong-disagree');
  renderSection('polarized', topPolarized, polLbl, () => 'verdict-mixed');
  renderSection('uncertain', topUncertain, q => `${Math.round(q.uPct)}% uncertain`, () => 'verdict-uncertain');

  document.getElementById('btn-agree').addEventListener('click', () => {
    sectionState.agree += 10;
    renderSection('agree', topAgree, agreeLbl, () => 'verdict-strong-agree');
  });
  document.getElementById('btn-disagree').addEventListener('click', () => {
    sectionState.disagree += 10;
    renderSection('disagree', topDisagree, disagreeLbl, () => 'verdict-strong-disagree');
  });
  document.getElementById('btn-polarized').addEventListener('click', () => {
    sectionState.polarized += 10;
    renderSection('polarized', topPolarized, polLbl, () => 'verdict-mixed');
  });
  document.getElementById('btn-uncertain').addEventListener('click', () => {
    sectionState.uncertain += 10;
    renderSection('uncertain', topUncertain, q => `${Math.round(q.uPct)}% uncertain`, () => 'verdict-uncertain');
  });
}

document.getElementById('insights-discipline').addEventListener('change', e => {
  insightsDiscipline = e.target.value;
  insightsPanel = populatePanelSelect(document.getElementById('insights-panel'), insightsDiscipline, insightsPanel);
  buildInsights();
});
document.getElementById('insights-panel').addEventListener('change', e => {
  insightsPanel = e.target.value;
  buildInsights();
});

// ==================== SYNCHRONOUS 0MS FIRST PAINT + BACKGROUND HYDRATION ====================
const initialSlug = location.hash ? location.hash.slice(1) : '';
if (dataLoaded && ARCHIVE_META) {
  displayOrder = [...Array(DATA.length).keys()];
  rebuildDataIndex();
  document.getElementById('masthead-meta').textContent =
    `${ARCHIVE_META.totalSurveys.toLocaleString()} entries · ${ARCHIVE_META.totalQuestions.toLocaleString()} questions · ${ARCHIVE_META.distinctPanels} panels · ${ARCHIVE_META.distinctDisciplines} disciplines`;
  disciplineFilter = populateDisciplineSelect(document.getElementById('discipline-select'), disciplineFilter, ARCHIVE_META.disciplineCounts, ARCHIVE_META.totalSurveys);
  panelFilter = populatePanelSelect(document.getElementById('panel-select'), disciplineFilter, panelFilter, true);
  renderPolls(initialSlug);
}

fetch('polls.json' + ASSET_V)
  .then(res => {
    if (!res.ok) throw new Error('HTTP ' + res.status);
    return res.json();
  })
  .then(loaded => {
    DATA = loaded;
    const usedSlugs = new Set();
    DATA.forEach(d => {
      if (!d.discipline) d.discipline = 'Economics';
      if (!d._slug) {
        let sl = slugify(d);
        let k = 2;
        while (usedSlugs.has(sl)) { sl = slugify(d) + '-' + k++; }
        d._slug = sl;
      }
      usedSlugs.add(d._slug);
      d.questions.forEach(q => {
        if (q.consensus && !q.consensus.maj) q.consensus.maj = computeMaj(q.consensus);
        if (q.proviso && !q.proviso.maj) q.proviso.maj = computeProvisoMaj(q.proviso);
      });
    });

    displayOrder = [...Array(DATA.length).keys()];
    rebuildDataIndex();
    if (sortMode !== 'newest') applySort();
    dataLoaded = true;
    fullDataLoaded = true;

    const totalQuestions = DATA.reduce((s, d) => s + d.questions.length, 0);
    const distinctPanels = new Set(DATA.map(d => d.panel)).size;
    const distinctDisciplines = new Set(DATA.map(d => d.discipline || 'Economics')).size;
    document.getElementById('masthead-meta').textContent =
      `${DATA.length.toLocaleString()} entries · ${totalQuestions.toLocaleString()} questions · ${distinctPanels} panels · ${distinctDisciplines} disciplines`;

    disciplineFilter = populateDisciplineSelect(document.getElementById('discipline-select'), disciplineFilter);
    panelFilter = populatePanelSelect(document.getElementById('panel-select'), disciplineFilter, panelFilter);
    insightsDiscipline = populateDisciplineSelect(document.getElementById('insights-discipline'), insightsDiscipline);
    insightsPanel = populatePanelSelect(document.getElementById('insights-panel'), insightsDiscipline, insightsPanel);

    const needsRerender = userInteracted || (initialSlug && !document.getElementById(initialSlug));
    if (needsRerender || !ARCHIVE_META) {
      renderPolls(initialSlug);
    } else {
      const items = getFiltered();
      const quotesCount = items.filter(d => d.questions.some(q => getQuoteCount(q) > 0)).length;
      const showingLen = Math.min(showCount, items.length);
      document.getElementById('result-count').textContent =
        `Showing ${showingLen} of ${items.length.toLocaleString()} matching entries (${quotesCount} with expert quotes)`;
      document.getElementById('load-more').style.display = showCount < items.length ? 'block' : 'none';
    }

    if (initialSlug) {
      const target = document.getElementById(initialSlug);
      if (target) setTimeout(() => target.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);
    }
    if (document.getElementById('page-insights').classList.contains('active')) {
      buildInsights();
    }

    const idle = window.requestIdleCallback || (fn => setTimeout(fn, 350));
    idle(() => { ensureQuotesLoaded().catch(() => {}); });
  })
  .catch(err => {
    console.error('Failed to load polls.json:', err);
    if (!dataLoaded) {
      document.getElementById('masthead-meta').textContent = 'Offline';
      document.getElementById('result-count').textContent = 'Unable to load polls.json';
      document.getElementById('grid').innerHTML =
        '<div class="empty-state">Could not load <code>polls.json</code>. If opening locally from disk, serve the <code>docs/</code> folder over HTTP (for example, <code>npx serve docs</code> or <code>python -m http.server -d docs</code>).</div>';
    }
  });
</script>
</body>
</html>'''


def build_html(meta, initial_polls):
    html = HTML_TEMPLATE
    html = html.replace('__ARCHIVE_META_JSON__', safe_inline_json(meta))
    html = html.replace('__INITIAL_POLLS_JSON__', safe_inline_json(initial_polls))
    html = html.replace('__PANEL_COHORTS_JSON__', safe_inline_json(PANEL_COHORTS))
    html = html.replace('__PANEL_SOURCE_TYPES_JSON__', safe_inline_json(PANEL_SOURCE_TYPES))
    return html


if __name__ == '__main__':
    main()
