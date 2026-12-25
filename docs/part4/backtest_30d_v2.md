# Part 4 Backtest — Latest 30 Days (Prompt v2 Baseline)

**Window:** 2026-11-25 12:00 UTC → 2026-12-25 12:00 UTC  
**Generated:** 2026-12-25 04:30 UTC  
**Comparison:** stored latest analysis vs manual golden labels.

## Summary metrics

| Metric | Result |
|---|---|
| Labelled items | 48 |
| Collected and matched in window | 48 |
| Manual relevant / Ignore | 13 / 35 |
| System relevant (caught) | 14 |
| Relevant caught (TP) | 12 |
| Missed relevant (FN) | 1 |
| False positives (FP) | 2 |
| Correct ignores (TN) | 33 |
| Recall | 92.3% |
| Precision | 85.7% |
| Rating exact agreement | 9/13 (69.2%) |
| Overrated / underrated (caught) | 3 / 0 |
| False High alarms | 1 |
| Business-line tag exact | 11/12 (91.7%) |
| Regulator tag exact | 12/12 (100.0%) |
| Heuristic fallback | 1 |
| Unanalysed / missing / unlabelled | 0 / 0 / 0 |

## What it caught

| Date | Source | Title | Manual label | System label | Flags |
|---|---|---|---|---|---|
| 29 Nov 2026 | AMCM | 兩家保險公司涉資料安全事故 金管局籲市民慎防詐騙 | Low · Insurance & Benefits, AMCM | Low · Insurance & Benefits, AMCM | match |
| 30 Nov 2026 | MPFA | Heightening Vigilance Against Cybersecurity Risks and Continuously Strengthening Cybersecurity Resilience | Medium · MPF, MPFA | Medium · MPF, MPFA | match |
| 30 Nov 2026 | SFC | New speech by Elisa Ng: Speech at 2026 APIC Pension and Social Security Funds Summit | Low · MPF, ORSO, SFC | Low · MPF, ORSO, SFC | match |
| 02 Dec 2026 | IA | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Low · MPF, Insurance & Benefits, IA, MPFA, SFC | Low · MPF, Insurance & Benefits, IA, MPFA, SFC | match |
| 02 Dec 2026 | SFC | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Low · MPF, Insurance & Benefits, SFC, MPFA, IA | Medium · MPF, Insurance & Benefits, SFC, MPFA, IA | Rating: manual Low, system Medium |
| 02 Dec 2026 | SFC | Circular to Licensed Corporations, SFC-licensed Virtual Asset Service Providers and Associated Entities - Anti | Low · MPF, Insurance & Benefits, SFC | Low · MPF, Insurance & Benefits, SFC | match |
| 08 Dec 2026 | IA | Insurance Authority publishes report of a thematic study on mental health and insurance in Hong Kong | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | match |
| 11 Dec 2026 | AMCM | 金管局籲居民提高警覺防詐騙 | Low · Insurance & Benefits, AMCM | Low · Insurance & Benefits, AMCM | match |
| 15 Dec 2026 | SFC | Circular to licensed corporations, SFC-licensed virtual asset service providers and associated entities – Prot | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | match |
| 21 Dec 2026 | SFC | Circular to intermediaries, SFC-licensed virtual asset service providers and associated entities – Reporting a | Low · MPF, ORSO, Insurance & Benefits, SFC | High · MPF, ORSO, Insurance & Benefits, SFC | Rating: manual Low, system High |
| 21 Dec 2026 | SFC | SFC issues comprehensive guidance to strengthen cybersecurity resilience of financial industry | Low · MPF, ORSO, Insurance & Benefits, SFC | Medium · MPF, SFC | Rating: manual Low, system Medium; Business-line tags differ |
| 23 Dec 2026 | IA | Insurance Authority urges industry stakeholders to maintain vigilance | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | match |

## What it missed

| Date | Source | Title | Manual label | System | Why manual review caught it |
|---|---|---|---|---|---|
| 09 Dec 2026 | SFC | New speech by Kelvin Wong: Panel Moderator’s Remarks at 2026 Global Forum on Private Pensions | Low · MPF, ORSO, SFC | Ignore · SFC | SFC chairman speech at Global Forum on Private Pensions on retirement outcomes/market infrastructure; relevant Low informational. |

## What it got wrong

| Date | Source | Title | Issue | Manual | System |
|---|---|---|---|---|---|
| 02 Dec 2026 | SFC | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Rating: manual Low, system Medium | Low · MPF, Insurance & Benefits, SFC, MPFA, IA | Medium · MPF, Insurance & Benefits, SFC, MPFA, IA |
| 09 Dec 2026 | SFC | New speech by Kelvin Wong: Panel Moderator’s Remarks at 2026 Global Forum on Private Pensions | Missed relevant | Low · MPF, ORSO, SFC | Ignore · SFC |
| 09 Dec 2026 | SFC | SFC bans Xu Tao for 21 months | False positive | Ignore · — | Low · MPF, SFC |
| 21 Dec 2026 | SFC | Circular to intermediaries, SFC-licensed virtual asset service providers and associated entities – R | Rating: manual Low, system High | Low · MPF, ORSO, Insurance & Benefits, SFC | High · MPF, ORSO, Insurance & Benefits, SFC |
| 21 Dec 2026 | SFC | SFC issues comprehensive guidance to strengthen cybersecurity resilience of financial industry | Rating: manual Low, system Medium; Business-line tags differ | Low · MPF, ORSO, Insurance & Benefits, SFC | Medium · MPF, SFC |
| 23 Dec 2026 | SFC | Circular on examination requirements for licensed individuals engaging in virtual asset-related acti | False positive; Heuristic fallback | Ignore · — | Unrated · Insurance & Benefits, SFC |

## Duplicate candidates

| Normalised title | Source / ID | Impact | Tags |
|---|---|---|---|
|  | AMCM / 1467 | Ignore | AMCM |
|  | AMCM / 1466 | Ignore | AMCM |
|  | AMCM / 1465 | Ignore | AMCM |
|  | AMCM / 1457 | Ignore | AMCM |
|  | AMCM / 1458 | Low | Insurance & Benefits, AMCM |
|  | AMCM / 1453 | Low | Insurance & Benefits, AMCM |
| 2026 10 | AMCM / 1462 | Ignore | AMCM |
| 2026 10 | AMCM / 1454 | Ignore | AMCM |
| hkma sfc ia and mpfa urge public to guard against scams and frauds following data breaches | SFC / 26PR203 | Medium | MPF, Insurance & Benefits, SFC, MPFA, IA |
| hkma sfc ia and mpfa urge public to guard against scams and frauds following data breaches | IA / 6cf5eb703a5975339e83e0d24bd9d7a3ee3f1819 | Low | MPF, Insurance & Benefits, IA, MPFA, SFC |

## Coverage and labelling status

- Every golden label matched a collected card in the window.
- Every collected card in the window has a manual label.

## Item-level comparison

| Date | Source | ID | Title | Manual | System | Method | Rationale |
|---|---|---|---|---|---|---|---|
| 26 Nov 2026 | SFC | 26PR199 | New speech by Elisa Ng: Speech at the Capital Markets Hong Kong Forum 2026 | Ignore · — | Ignore · SFC | llm | Speech on capital markets/RMB internationalisation; outside GUM scope. |
| 26 Nov 2026 | SFC | 26PR200 | SFC obtains disqualification orders against three former directors of China Longevity Group Company  | Ignore · — | Ignore · SFC | llm | Director disqualification for listed-company misstatements; not MPF/insurance intermediary. |
| 27 Nov 2026 | AMCM | 1451 | 2026年第三季澳門綜合利率 | Ignore · — | Ignore · AMCM | llm | AMCM quarterly interest-rate statistic; outside GUM scope. |
| 27 Nov 2026 | AMCM | 1452 | 2026年6月證券投資調查結果 | Ignore · — | Ignore · AMCM | llm | Securities investment survey statistics; outside GUM scope. |
| 29 Nov 2026 | AMCM | 1453 | 兩家保險公司涉資料安全事故 金管局籲市民慎防詐騙 | Low · Insurance & Benefits, AMCM | Low · Insurance & Benefits, AMCM | llm | AMCM notice on data security incidents at two insurers; relevant to Macau group insurance servicing; informational, restates existing duties. |
| 30 Nov 2026 | MPFA | /en/-/media/files/supervision/mpf-intermediaries/circulars/cir-20261130-e.pdf | Heightening Vigilance Against Cybersecurity Risks and Continuously Strengthening Cybersecurity Resil | Medium · MPF, MPFA | Medium · MPF, MPFA | llm | MPFA circular to intermediaries reiterating cybersecurity governance and incident reporting; guidance/expectations, no new deadline. |
| 30 Nov 2026 | SFC | 26PR201 | New speech by Elisa Ng: Speech at 2026 APIC Pension and Social Security Funds Summit | Low · MPF, ORSO, SFC | Low · MPF, ORSO, SFC | llm | SFC speech on private assets in pension portfolios; informational relevant to MPF/ORSO fund menus; no new duty. |
| 01 Dec 2026 | SFC | 26PR202 | New speech by Elisa Ng: Speech at AFA Executive Seminar | Ignore · — | Ignore · SFC | llm | Tokenisation keynote speech; general market commentary. |
| 02 Dec 2026 | IA | 6cf5eb703a5975339e83e0d24bd9d7a3ee3f1819 | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Low · MPF, Insurance & Benefits, IA, MPFA, SFC | Low · MPF, Insurance & Benefits, IA, MPFA, SFC | llm | Joint HKMA/SFC/IA/MPFA scam warning after data breaches; informational awareness for GUM member communications; no new duty. |
| 02 Dec 2026 | SFC | 26PR203 | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Low · MPF, Insurance & Benefits, SFC, MPFA, IA | Medium · MPF, Insurance & Benefits, SFC, MPFA, IA | llm | SFC copy of joint regulator scam warning (duplicates IA 1 Dec item); informational Low, no new duty. |
| 02 Dec 2026 | SFC | 26EC81 | Circular to Licensed Corporations, SFC-licensed Virtual Asset Service Providers and Associated Entit | Low · MPF, Insurance & Benefits, SFC | Low · MPF, Insurance & Benefits, SFC | llm | AML/CFT webinar materials for SFC licensed firms; useful compliance training resource (borderline Low), no new duty. |
| 03 Dec 2026 | AMCM | 1454 | 2026年10月貨幣及金融統計 | Ignore · — | Ignore · AMCM | llm | Monetary and financial statistics release. |
| 03 Dec 2026 | SFC | 26EC82 | Online Seminar on the Uncertificated Securities Market (USM) Regime | Ignore · — | Ignore · SFC | llm | Online seminar on USM regime for brokerage operations; event notice. |
| 04 Dec 2026 | SFC | 26PR204 | New speech by Rico Leung: Speech at the 10th Anniversary Ceremony of Shenzhen-Hong Kong Stock Connec | Ignore · — | Ignore · SFC | llm | Stock Connect anniversary speech; outside GUM scope. |
| 04 Dec 2026 | SFC | 26EC83 | Circular to intermediaries SFC and HKMA joint product survey 2026 | Ignore · — | Ignore · SFC | llm | SFC/HKMA joint product survey for Type 1/4 licensed firms; GUM not in scope. |
| 04 Dec 2026 | SFC | 26PR205 | SFC commences legal proceedings against former directors and senior management of Victory City Inter | Ignore · — | Ignore · SFC | llm | Legal proceedings against listed-company directors; outside GUM scope. |
| 07 Dec 2026 | SFC | 26PR206 | New speech by Kelvin Wong: Keynote at CIMA Annual Dinner 2026 | Ignore · — | Ignore · SFC | llm | Corporate governance dinner keynote; outside GUM scope. |
| 07 Dec 2026 | SFC | 26PR207 | SFC welcomes first four Hong Kong ETF cross-listings in Malaysia | Ignore · — | Ignore · SFC | llm | ETF cross-listing milestone; outside GUM scope. |
| 07 Dec 2026 | SFC | 26PR208 | SFC suspends dealings in ContiOcean shares over suspected IPO rigging | Ignore · — | Ignore · SFC | llm | Trading suspension for suspected IPO rigging; outside GUM scope. |
| 08 Dec 2026 | IA | b90163cd3c04e235b72db8daf1a3c535702001c2 | Insurance Authority publishes report of a thematic study on mental health and insurance in Hong Kong | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | llm | IA thematic study on mental health and insurance; informational relevant to employee benefits, no new duty. |
| 08 Dec 2026 | SFC | 26PR209 | Market Misconduct Tribunal bans Sir Dickson Poon from listed company management and securities tradi | Ignore · — | Ignore · — | llm | Market Misconduct Tribunal order against listed-company director; outside GUM scope. |
| 09 Dec 2026 | IA | e69cd0b9754e0c3f8fde07239805758b6ddd3570 | Insurance Authority publishes its Annual Report 2025-26 | Ignore · — | Ignore · IA | llm | Annual report publication; routine. |
| 09 Dec 2026 | SFC | 26PR211 | New speech by Kelvin Wong: Panel Moderator’s Remarks at 2026 Global Forum on Private Pensions | Low · MPF, ORSO, SFC | Ignore · SFC | llm | SFC chairman speech at Global Forum on Private Pensions on retirement outcomes/market infrastructure; relevant Low informational. |
| 09 Dec 2026 | SFC | 26PR210 | SFC bans Xu Tao for 21 months | Ignore · — | Low · MPF, SFC | llm | SFC ban of individual licensed representative at an asset manager; no MPF/insurer nexus or new GUM duty. |
| 10 Dec 2026 | SFC | 26PR212 | New speech by Kelvin Wong: Speech at the ceremony of HKEJ’s Listed Company Awards of Excellence 2026 | Ignore · — | Ignore · SFC | llm | Listed-company awards speech; routine. |
| 11 Dec 2026 | SFC | 26EC84 | Circular to intermediaries Infrastructure migration of HKEX Access Management Portal for ECP | Ignore · — | Ignore · SFC | llm | HKEX Access Management Portal migration for securities HKIDR reporting; outside GUM scope. |
| 11 Dec 2026 | AMCM | 1458 | 金管局籲居民提高警覺防詐騙 | Low · Insurance & Benefits, AMCM | Low · Insurance & Benefits, AMCM | llm | AMCM public fraud/cyber alert affecting financial institutions; relevant awareness for Macau benefits servicing; no new duty. |
| 11 Dec 2026 | AMCM | 1457 | “過數易”下週一新增人民幣服務 本澳快速支付系統邁入三幣並行新階段 | Ignore · — | Ignore · AMCM | llm | Faster Payment System service update; not insurance/pension. |
| 11 Dec 2026 | AMCM | 1461 | 澳門金管局赴聖多美和普林西比出席ASEL會員大會及年會 分享澳門保險業發展及強制車險數碼監管創新經驗 | Ignore · — | Ignore · AMCM | llm | Conference attendance and motor-insurance experience sharing. |
| 15 Dec 2026 | AMCM | 1462 | 2026年10月物業按揭貸款統計 | Ignore · — | Ignore · AMCM | llm | Property mortgage loan statistics. |
| 15 Dec 2026 | AMCM | 1463 | 2026年11月外匯儲備數字及澳匯指數 | Ignore · — | Ignore · AMCM | llm | Foreign exchange reserves and Pataca index statistics. |
| 15 Dec 2026 | SFC | 26EC86 | Circular to licensed corporations, SFC-licensed virtual asset service providers and associated entit | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | llm | SFC circular on client data protection and breach handling; relevant benchmark for GUM client-data controls; no direct GUM duty. |
| 15 Dec 2026 | SFC | 26PR213 | SFC bans Pun Ko Fung for life for serious misconduct | Ignore · — | Ignore · SFC | llm | Life ban of former securities broker responsible officer; outside GUM scope. |
| 17 Dec 2026 | AMCM | 1464 | 慎防涉及手機近場通訊（NFC）功能的詐騙 | Ignore · — | Ignore · AMCM | llm | General NFC scam warning; not specific to insurance/pension. |
| 17 Dec 2026 | SFC | 26PR214 | SFC shares latest data on Hong Kong’s 2026 markets | Ignore · — | Ignore · SFC | llm | SFC quarterly market statistics/report; general market data. |
| 18 Dec 2026 | SFC | 26PR215 | New speech by Elisa Ng: Keynote address at Hong Kong REITS Association Seminar | Ignore · — | Ignore · SFC | llm | REIT market keynote speech; outside GUM scope. |
| 18 Dec 2026 | SFC | 26PR216 | SFC welcomes Process Review Panel Report 2025-26 | Ignore · — | Ignore · SFC | llm | SFC Process Review Panel report on internal case handling; no new duty. |
| 19 Dec 2026 | AMCM | 1465 | 中國人民銀行委任葡語國家人民幣清算行 | Ignore · — | Ignore · AMCM | llm | RMB clearing bank appointment; outside GUM scope. |
| 21 Dec 2026 | SFC | 26EC87 | Circular to intermediaries, SFC-licensed virtual asset service providers and associated entities – R | Low · MPF, ORSO, Insurance & Benefits, SFC | High · MPF, ORSO, Insurance & Benefits, SFC | llm | SFC cyber incident reporting circular addressed to SFC licensed/registered firms; GUM is not SFC-licensed, so industry benchmark only, not a direct High obligation. |
| 21 Dec 2026 | SFC | 26EC88 | Circular to licensed virtual asset service providers, associated entities and licensed corporations  | Ignore · — | Ignore · SFC | llm | Virtual-asset client withdrawal safeguards for licensed VA firms; outside GUM scope. |
| 21 Dec 2026 | SFC | 26EC89 | Circular to licensed corporations – Safeguarding internet trading systems, monitoring client transac | Ignore · — | Ignore · SFC | llm | Internet trading system safeguards for licensed corporations; outside GUM scope. |
| 21 Dec 2026 | SFC | 26PR217 | SFC issues comprehensive guidance to strengthen cybersecurity resilience of financial industry | Low · MPF, ORSO, Insurance & Benefits, SFC | Medium · MPF, SFC | llm | SFC cybersecurity guidance for licensed firms; sector guidance/benchmark, no direct obligation for GUM; relevant Low. |
| 23 Dec 2026 | IA | d8d18bc57fa07e950fc9cb1950020723c21ee605 | Insurance Authority urges industry stakeholders to maintain vigilance | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | llm | IA general vigilance notice to industry; Low awareness, no new obligation. |
| 23 Dec 2026 | AMCM | 1466 | “反詐程式”資料庫預警提示 延伸至“跨境支付通” 司警局與金管局深化協作 築牢跨境資金安全防線 | Ignore · — | Ignore · AMCM | llm | Cross-border payment anti-scam notice; outside GUM scope. |
| 23 Dec 2026 | AMCM | 1467 | 債券通“南向通”輻射澳門債券市場正式啓動 | Ignore · — | Ignore · AMCM | llm | Bond Connect market infrastructure news; outside GUM scope. |
| 23 Dec 2026 | SFC | 26EC76 | Circular on examination requirements for licensed individuals engaging in virtual asset-related acti | Ignore · — | Unrated · Insurance & Benefits, SFC | heuristic_fallback | Examination requirements for SFC-licensed individuals in virtual-asset activities; outside GUM's MPF/ORSO/benefits scope. |
| 24 Dec 2026 | IA | 3d9d434ce508fdcfa98a7ed5bbbaeea79dcc404a | Appointments to Insurance Authority announced (Government press release) | Ignore · — | Ignore · IA | llm | Board appointment announcement; routine. |
| 24 Dec 2026 | IA | a6bb63fa9c5693872d8f050c6290610d8a446640 | Insurance Authority welcomes appointments of Non-Executive Directors | Ignore · — | Ignore · IA | llm | Board appointment announcement; routine. |
