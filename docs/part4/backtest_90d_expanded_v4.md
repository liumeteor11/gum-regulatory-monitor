# Part 4 Backtest — Full 3 Months (Expanded MPFA, Prompt v4)

**Window:** 2026-09-26 12:00 UTC → 2026-12-25 12:00 UTC  
**Generated:** 2026-12-25 05:41 UTC  
**Comparison:** stored latest analysis vs manual golden labels.

## Summary metrics

| Metric | Result |
|---|---|
| Labelled items | 133 |
| Collected and matched in window | 133 |
| Manual relevant / Ignore | 42 / 91 |
| System relevant (caught) | 42 |
| Relevant caught (TP) | 41 |
| Missed relevant (FN) | 1 |
| False positives (FP) | 1 |
| Correct ignores (TN) | 90 |
| Recall | 97.6% |
| Precision | 97.6% |
| Rating exact agreement | 38/42 (90.5%) |
| Overrated / underrated (caught) | 3 / 0 |
| False High alarms | 1 |
| Business-line tag exact | 35/41 (85.4%) |
| Regulator tag exact | 41/41 (100.0%) |
| Heuristic fallback | 0 |
| Unanalysed / missing / unlabelled | 0 / 0 / 0 |

## What it caught

| Date | Source | Title | Manual label | System label | Flags |
|---|---|---|---|---|---|
| 28 Sep 2026 | MPFA | Enhanced measures to protect MPF scheme members Combat false early withdrawal of MPF | Medium · MPF, MPFA | Medium · MPF, MPFA | match |
| 30 Sep 2026 | IA | Latest edition of Conduct In Focus discusses insurance-related social media trends and intermediary conduct ma | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | match |
| 04 Oct 2026 | MPFA | MPFA Chairman’s Blog - eMPF™ launches one-stop MPF Account Information Enquiry Service | Low · MPF, MPFA | Medium · MPF, MPFA | Rating: manual Low, system Medium |
| 06 Oct 2026 | MPFA | MPFA releases provisional data on MPF investment returns | Low · MPF, MPFA | Low · MPF, MPFA | match |
| 07 Oct 2026 | SFC | SFC to proceed with enhancements to Hong Kong’s retail fund regime code | Medium · MPF, ORSO, SFC | Medium · MPF, ORSO, SFC | match |
| 13 Oct 2026 | MPFA | MPFA and eMPF Company Chairman encourages employers to take a long-term view to strengthen employees’ retireme | Low · MPF, MPFA | Low · MPF, MPFA | match |
| 14 Oct 2026 | IA | Insurance intermediaries disciplined for breaching anti-money laundering and counter-financing of terrorism co | Medium · Insurance & Benefits, IA | Medium · Insurance & Benefits, IA | match |
| 23 Oct 2026 | IA | Insurance Authority releases provisional statistics for the first half of 2026 | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | match |
| 25 Oct 2026 | MPFA | MPFA Chairman’s Blog - A New Chapter for MPF Full Portability | Low · MPF, MPFA | High · MPF, MPFA | Rating: manual Low, system High |
| 27 Oct 2026 | MPFA | MPFA reminds occupational retirement scheme administrators and employers of importance in complying with statu | Low · ORSO, MPFA | Medium · ORSO, MPFA | Rating: manual Low, system Medium |
| 28 Oct 2026 | SFC | Circular to applicants seeking SFC authorisation of unit trusts and mutual funds - Launch of a new Fund Author | Low · MPF, ORSO, SFC | Low · MPF, ORSO, SFC | match |
| 28 Oct 2026 | SFC | Supplemental circular to management companies of SFC-authorised funds on liquidity risk management | Low · MPF, ORSO, SFC | Low · MPF, ORSO, SFC | match |
| 28 Oct 2026 | SFC | SFC issues guidance to support enhancements to Hong Kong’s retail fund regime | Low · MPF, ORSO, SFC | Low · ORSO, SFC | Business-line tags differ |
| 02 Nov 2026 | IA | Insurance Authority highlights AI strategy to enhance protection and resilience at the Hong Kong FinTech Week | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | match |
| 02 Nov 2026 | SFC | SFC survey highlights wider AI adoption and challenges to responsible scaling | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | match |
| 04 Nov 2026 | IA | Insurance Authority launches public consultation on review of annual fees and premium levy | Medium · Insurance & Benefits, IA | Medium · Insurance & Benefits, IA | match |
| 06 Nov 2026 | SFC | SFC concludes consultation on further restricting use of misleading names by unregulated entities to protect i | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | match |
| 11 Nov 2026 | IA | Insurance Authority bans Lim Ka Kit from being an insurance intermediary for nine months in a joint enforcemen | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | match |
| 20 Nov 2026 | IA | Annual statistics of Hong Kong insurance industry in 2025 | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | match |
| 20 Nov 2026 | SFC | Circular to Licensed Corporations, SFC-licensed Virtual Asset Service Providers and Associated Entities - Anti | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | match |
| 23 Nov 2026 | MPFA | MPFA Releases the September 2026 Issue of the Mandatory Provident Fund Schemes Statistical Digest Quarterly Re | Low · MPF, MPFA | Low · MPF, MPFA | match |
| 25 Nov 2026 | MPFA | Phase One MPF Full Portability to commence on 21 December Trustees begin issuing notices to MPF scheme members | High · MPF, MPFA | High · MPF, MPFA | match |
| 29 Nov 2026 | AMCM | 兩家保險公司涉資料安全事故 金管局籲市民慎防詐騙 | Low · Insurance & Benefits, AMCM | Low · Insurance & Benefits, AMCM | match |
| 30 Nov 2026 | MPFA | Heightening Vigilance Against Cybersecurity Risks and Continuously Strengthening Cybersecurity Resilience | Medium · MPF, MPFA | Medium · MPF, ORSO, Insurance & Benefits, MPFA | Business-line tags differ |
| 30 Nov 2026 | SFC | New speech by Elisa Ng: Speech at 2026 APIC Pension and Social Security Funds Summit | Low · MPF, ORSO, SFC | Low · MPF, ORSO, SFC | match |
| 02 Dec 2026 | IA | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Low · MPF, Insurance & Benefits, IA, MPFA, SFC | Low · MPF, ORSO, Insurance & Benefits, IA, MPFA, SFC | Business-line tags differ |
| 02 Dec 2026 | MPFA | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Low · MPF, Insurance & Benefits, MPFA, IA, SFC | Low · MPF, ORSO, Insurance & Benefits, MPFA, SFC, IA | Business-line tags differ |
| 02 Dec 2026 | SFC | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Low · MPF, Insurance & Benefits, SFC, MPFA, IA | Low · MPF, ORSO, Insurance & Benefits, MPFA, IA, SFC | Business-line tags differ |
| 02 Dec 2026 | SFC | Circular to Licensed Corporations, SFC-licensed Virtual Asset Service Providers and Associated Entities - Anti | Low · MPF, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | Business-line tags differ |
| 03 Dec 2026 | MPFA | MPFA welcomes court ruling on unregistered MPF marketing | Medium · MPF, MPFA | Medium · MPF, MPFA | match |
| 06 Dec 2026 | MPFA | MPFA Chairman’s Blog - Global experts gather in Hong Kong to advance retirement protection | Low · MPF, MPFA | Low · MPF, MPFA | match |
| 08 Dec 2026 | IA | Insurance Authority publishes report of a thematic study on mental health and insurance in Hong Kong | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | match |
| 08 Dec 2026 | MPFA | 2026 Global Forum on Private Pensions Opens | Low · MPF, MPFA | Low · MPF, MPFA | match |
| 09 Dec 2026 | SFC | New speech by Kelvin Wong: Panel Moderator’s Remarks at 2026 Global Forum on Private Pensions | Low · MPF, ORSO, SFC | Low · MPF, ORSO, SFC | match |
| 11 Dec 2026 | AMCM | 金管局籲居民提高警覺防詐騙 | Low · Insurance & Benefits, AMCM | Low · Insurance & Benefits, AMCM | match |
| 14 Dec 2026 | MPFA | Heightening Vigilance Against Cybersecurity Risks and Continuously Strengthening Cybersecurity Resilience | Medium · ORSO, MPFA | Medium · ORSO, MPFA | match |
| 15 Dec 2026 | SFC | Circular to licensed corporations, SFC-licensed virtual asset service providers and associated entities – Prot | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | match |
| 18 Dec 2026 | MPFA | Latest Changes to MPF Guidelines (December 2026) | High · MPF, MPFA | High · MPF, MPFA | match |
| 21 Dec 2026 | SFC | Circular to intermediaries, SFC-licensed virtual asset service providers and associated entities – Reporting a | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | match |
| 21 Dec 2026 | SFC | SFC issues comprehensive guidance to strengthen cybersecurity resilience of financial industry | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | match |
| 23 Dec 2026 | IA | Insurance Authority urges industry stakeholders to maintain vigilance | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | match |

## What it missed

| Date | Source | Title | Manual label | System | Why manual review caught it |
|---|---|---|---|---|---|
| 12 Oct 2026 | AMCM | 第009/2023號違法行為程序｜科處行政處罰的公示通知 | Low · Insurance & Benefits, AMCM | Ignore · AMCM | Individual administrative fine under Macau insurance-intermediary law; relevant conduct awareness for Macau insurance advisory, no new GUM duty. |

## What it got wrong

| Date | Source | Title | Issue | Manual | System |
|---|---|---|---|---|---|
| 04 Oct 2026 | MPFA | MPFA Chairman’s Blog - eMPF™ launches one-stop MPF Account Information Enquiry Service | Rating: manual Low, system Medium | Low · MPF, MPFA | Medium · MPF, MPFA |
| 12 Oct 2026 | AMCM | 第009/2023號違法行為程序｜科處行政處罰的公示通知 | Missed relevant | Low · Insurance & Benefits, AMCM | Ignore · AMCM |
| 25 Oct 2026 | MPFA | MPFA Chairman’s Blog - A New Chapter for MPF Full Portability | Rating: manual Low, system High | Low · MPF, MPFA | High · MPF, MPFA |
| 27 Oct 2026 | MPFA | MPFA reminds occupational retirement scheme administrators and employers of importance in complying  | Rating: manual Low, system Medium | Low · ORSO, MPFA | Medium · ORSO, MPFA |
| 28 Oct 2026 | SFC | SFC issues guidance to support enhancements to Hong Kong’s retail fund regime | Business-line tags differ | Low · MPF, ORSO, SFC | Low · ORSO, SFC |
| 30 Nov 2026 | MPFA | Heightening Vigilance Against Cybersecurity Risks and Continuously Strengthening Cybersecurity Resil | Business-line tags differ | Medium · MPF, MPFA | Medium · MPF, ORSO, Insurance & Benefits, MPFA |
| 02 Dec 2026 | IA | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Business-line tags differ | Low · MPF, Insurance & Benefits, IA, MPFA, SFC | Low · MPF, ORSO, Insurance & Benefits, IA, MPFA, SFC |
| 02 Dec 2026 | MPFA | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Business-line tags differ | Low · MPF, Insurance & Benefits, MPFA, IA, SFC | Low · MPF, ORSO, Insurance & Benefits, MPFA, SFC, IA |
| 02 Dec 2026 | SFC | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Business-line tags differ | Low · MPF, Insurance & Benefits, SFC, MPFA, IA | Low · MPF, ORSO, Insurance & Benefits, MPFA, IA, SFC |
| 02 Dec 2026 | SFC | Circular to Licensed Corporations, SFC-licensed Virtual Asset Service Providers and Associated Entit | Business-line tags differ | Low · MPF, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC |
| 10 Dec 2026 | MPFA | About 100 pension supervisors and regulators around the world participate in thematic workshop on eM | False positive | Ignore · — | Low · MPF, MPFA |

## Duplicate candidates

| Normalised title | Source / ID | Impact | Tags |
|---|---|---|---|
| hkma sfc ia and mpfa urge public to guard against scams and frauds following data breaches | SFC / 26PR203 | Low | MPF, ORSO, Insurance & Benefits, MPFA, IA, SFC |
| hkma sfc ia and mpfa urge public to guard against scams and frauds following data breaches | MPFA / /en/info-centre/press-releases/20261202 | Low | MPF, ORSO, Insurance & Benefits, MPFA, SFC, IA |
| hkma sfc ia and mpfa urge public to guard against scams and frauds following data breaches | IA / 6cf5eb703a5975339e83e0d24bd9d7a3ee3f1819 | Low | MPF, ORSO, Insurance & Benefits, IA, MPFA, SFC |

## Coverage and labelling status

- Every golden label matched a collected card in the window.
- Every collected card in the window has a manual label.

## Item-level comparison

| Date | Source | ID | Title | Manual | System | Method | Rationale |
|---|---|---|---|---|---|---|---|
| 28 Sep 2026 | MPFA | /en/info-centre/press-releases/20260928 | Enhanced measures to protect MPF scheme members Combat false early withdrawal of MPF | Medium · MPF, MPFA | Medium · MPF, MPFA | llm | Enhanced measures against false early withdrawal of MPF; updated form MPF(S)-W(O) and original-document checks affect member withdrawal support. |
| 28 Sep 2026 | SFC | 26PR156 | SFC and AFRC extend regulatory cooperation to financial reporting of licensed firms and funds under  | Ignore · — | Ignore · SFC | llm | SFC/AFRC financial-reporting MoU; securities accounting scope. |
| 28 Sep 2026 | SFC | 26PR155 | New speech by Kelvin Wong: Remarks at SFC and Accounting and Financial Reporting Council’s MoU Signi | Ignore · — | Ignore · SFC | llm | Speech at SFC/AFRC MoU ceremony; general market commentary. |
| 28 Sep 2026 | SFC | 26PR157 | SFC shares updates with securities industry on scam prevention and cybersecurity | Ignore · — | Ignore · SFC | llm | Brokers' Forum recap on scam prevention/cybersecurity for securities brokers; event recap. |
| 29 Sep 2026 | SFC | 26PR158 | SFC reprimands and fines Zheng Da International Financial Holding Limited $7 million and suspends it | Ignore · — | Ignore · SFC | llm | Disciplinary action against securities firm/responsible officer; outside GUM scope. |
| 30 Sep 2026 | IA | e515b440d9a1cb44ad16669fb57b052731c2d549 | Latest edition of Conduct In Focus discusses insurance-related social media trends and intermediary  | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | llm | Institutional conduct update on social media trends for insurance intermediaries; informational Low. |
| 30 Sep 2026 | SFC | 26EC59 | Securities and Futures Commission & Securities Commission Malaysia Memorandum of Understanding on Si | Ignore · — | Ignore · SFC | llm | SFC-Malaysia MoU on simplified disclosure; securities listing scope. |
| 30 Sep 2026 | SFC | 26EC60 | Circular to intermediaries Obtaining client consent under the Hong Kong Investor Identification Regi | Ignore · — | Ignore · SFC | llm | Circular on client consent under HKIDR; securities-market reporting. |
| 30 Sep 2026 | SFC | 26EC61 | Circular to Intermediaries Roadmap for Implementing the Hong Kong Investor Identification Regime for | Ignore · — | Ignore · SFC | llm | Circular on HKIDR-DM roadmap; securities-market reporting. |
| 30 Sep 2026 | SFC | 26PR159 | SFC, Securities Commission Malaysia announce Single Submission Arrangement to streamline simultaneou | Ignore · — | Ignore · SFC | llm | Malaysia-HK listing arrangement; outside GUM scope. |
| 04 Oct 2026 | MPFA | /en/info-centre/press-releases/20261004 | MPFA Chairman’s Blog - eMPF™ launches one-stop MPF Account Information Enquiry Service | Low · MPF, MPFA | Medium · MPF, MPFA | llm | eMPF one-stop MPF Account Information Enquiry Service; Low service enhancement relevant to member support. |
| 06 Oct 2026 | MPFA | /en/info-centre/press-releases/20261006 | MPFA releases provisional data on MPF investment returns | Low · MPF, MPFA | Low · MPF, MPFA | llm | Provisional MPF investment-return data; Low data release for GUM MPF research. |
| 06 Oct 2026 | SFC | 26PR160 | Hong Kong’s securities brokers post strong earnings growth in first half of 2026 | Ignore · — | Ignore · SFC | llm | Securities brokers' earnings data; outside GUM scope. |
| 07 Oct 2026 | SFC | 26PR161 | SFC to proceed with enhancements to Hong Kong’s retail fund regime code | Medium · MPF, ORSO, SFC | Medium · MPF, ORSO, SFC | llm | SFC consultation conclusions enhance retail fund regime and amend MPF/PRF codes from Nov 2026; affects fund menus and benchmarking. |
| 08 Oct 2026 | SFC | 26PR162 | SFC, AFRC and the Exchange join forces to address disclaimers of opinion solely relating to going co | Ignore · — | Ignore · SFC | llm | Audit/going-concern disclaimer cooperation; outside GUM scope. |
| 08 Oct 2026 | SFC | 26PR163 | SFC hosts meeting of IOSCO’s Committee on Issuer Accounting, Audit and Disclosure | Ignore · — | Ignore · SFC | llm | IOSCO accounting/audit/disclosure committee meeting; outside GUM scope. |
| 09 Oct 2026 | SFC | 26PR164 | New speech by Julia Leung: Keynote address at ASIFMA’s Future of Liquidity in Asia Pacific Capital M | Ignore · — | Ignore · SFC | llm | Uncertificated securities market registrars; securities operations. |
| 12 Oct 2026 | AMCM | 1436 | 第009/2023號違法行為程序｜科處行政處罰的公示通知 | Low · Insurance & Benefits, AMCM | Ignore · AMCM | llm | Individual administrative fine under Macau insurance-intermediary law; relevant conduct awareness for Macau insurance advisory, no new GUM duty. |
| 12 Oct 2026 | SFC | 26PR166 | SFC approves six securities registrars for upcoming uncertificated securities market regime | Ignore · — | Ignore · SFC | llm | Uncertificated securities market registrars; securities operations. |
| 12 Oct 2026 | SFC | 26PR165 | SFC proceeds to strengthen targeted tools to tackle IPO-related and other corporate misconduct | Ignore · — | Ignore · SFC | llm | IPO/corporate misconduct enforcement tools; outside GUM scope. |
| 13 Oct 2026 | MPFA | /en/info-centre/press-releases/20261013 | MPFA and eMPF Company Chairman encourages employers to take a long-term view to strengthen employees | Low · MPF, MPFA | Low · MPF, MPFA | llm | MPFA/eMPF chairman encourages employers on long-term retirement support; Low informational. |
| 13 Oct 2026 | SFC | 26EC64 | Circular to Licensed Corporations, SFC-licensed Virtual Asset Service Providers and Associated Entit | Ignore · — | Ignore · SFC | llm | AML/CFT webinar invitation for licensed firms; event notice, no new duty or materials. |
| 13 Oct 2026 | SFC | 26PR167 | New speech by Kelvin Wong: Keynote Remarks at IOSCO World Investor Week 2026 - Strike the Gong for F | Ignore · — | Ignore · SFC | llm | IOSCO World Investor Week speech; general market commentary. |
| 13 Oct 2026 | SFC | 26PR168 | SFC takes action against suspected IPO-rigging syndicates and suspends dealings in Baicha shares | Ignore · — | Ignore · SFC | llm | IPO-rigging action/suspension of Baicha shares; outside GUM scope. |
| 13 Oct 2026 | SFC | 26EC62 | Circular to licensed corporations carrying out sponsor work and engaging in bookbuilding and placing | Ignore · — | Ignore · SFC | llm | Sponsor/bookbuilding circular; securities market operations. |
| 13 Oct 2026 | SFC | 26PR169 | SFC recognises progress in sponsors’ work and urges sustained vigilance | Ignore · — | Ignore · SFC | llm | Sponsor work progress report; outside GUM scope. |
| 14 Oct 2026 | IA | d5d8a357e5275ad2308dc92d4bbc172aa01c5d43 | Insurance intermediaries disciplined for breaching anti-money laundering and counter-financing of te | Medium · Insurance & Benefits, IA | Medium · Insurance & Benefits, IA | llm | Insurance intermediaries disciplined for AML/CFT breaches; conduct enforcement relevant to GUM's insurance advisory compliance. |
| 16 Oct 2026 | SFC | 26PR170 | New speech by Kelvin Wong: Remarks at the IFAPC’s 25th anniversary and Outstanding Listed Companies  | Ignore · — | Ignore · SFC | llm | IFAPC anniversary awards speech; outside GUM scope. |
| 16 Oct 2026 | SFC | 26PR171 | SFC welcomes HKEX’s proposal to implement T+1 settlement in Hong Kong’s stock market | Ignore · — | Ignore · SFC | llm | HKEX T+1 settlement proposal; securities market operations. |
| 16 Oct 2026 | SFC | 26PR172 | SFC welcomes re-appointment of Non-Executive Directors | Ignore · — | Ignore · SFC | llm | Non-executive director reappointment; routine. |
| 21 Oct 2026 | AMCM | 1441 | 金管局提醒市民警惕偽冒金融機構信息 | Ignore · — | Ignore · AMCM | llm | General payment-scam awareness notice about MPay; not insurance/pension. |
| 22 Oct 2026 | SFC | 26PR173 | SFC commences MMT proceedings against GEM-listed Taste•Gourmet’s top executives and associates over  | Ignore · — | Ignore · SFC | llm | MMT proceedings against listed-company executives; outside GUM scope. |
| 23 Oct 2026 | IA | 6fa5a5c8f96936c6eaecb55702321b90ae56d2af | Insurance Authority releases provisional statistics for the first half of 2026 | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | llm | Provisional insurance-industry statistics; borderline Low data release supporting GUM market/benefits benchmarking, no new duty. |
| 25 Oct 2026 | MPFA | /en/info-centre/press-releases/20261025 | MPFA Chairman’s Blog - A New Chapter for MPF Full Portability | Low · MPF, MPFA | High · MPF, MPFA | llm | Chairman's Blog on MPF Full Portability; Low informational thought leadership, not the rule itself. |
| 26 Oct 2026 | SFC | 26PR174 | SFC approves first-ever secondary trading of tokenised public funds | Ignore · — | Ignore · SFC | llm | Tokenised public fund secondary trading; virtual-asset/tokenisation outside GUM scope. |
| 27 Oct 2026 | MPFA | /en/info-centre/press-releases/20261027 | MPFA reminds occupational retirement scheme administrators and employers of importance in complying  | Low · ORSO, MPFA | Medium · ORSO, MPFA | llm | MPFA reminder to ORSO administrators/employers of statutory audit obligations; governance reminder, no new rule. |
| 28 Oct 2026 | SFC | 26PR175 | SFC welcomes launch of Platform and Nominee Services on Integrated Fund Platform | Ignore · — | Ignore · SFC | llm | Integrated Fund Platform nominee services launch; fund infrastructure outside GUM duties. |
| 28 Oct 2026 | SFC | 26EC68 | Circular to applicants seeking SFC authorisation of unit trusts and mutual funds - Launch of a new F | Low · MPF, ORSO, SFC | Low · MPF, ORSO, SFC | llm | Circular on new fund authorisation process for SFC-authorised funds; informational Low for MPF/ORSO fund-menu work. |
| 28 Oct 2026 | SFC | 26EC67 | Supplemental circular to management companies of SFC-authorised funds on liquidity risk management | Low · MPF, ORSO, SFC | Low · MPF, ORSO, SFC | llm | Supplemental circular on liquidity risk management for SFC-authorised funds; informational Low benchmark for fund menus. |
| 28 Oct 2026 | SFC | 26PR176 | SFC issues guidance to support enhancements to Hong Kong’s retail fund regime | Low · MPF, ORSO, SFC | Low · ORSO, SFC | llm | SFC guidance on revised UT Code and KFS templates; relevant Low benchmark for MPF/ORSO fund benchmarking and disclosures. |
| 30 Oct 2026 | SFC | 26PR177 | New speech by Kelvin Wong: Keynote speech at HKSA’s 47th Anniversary Financial Innovation Forum | Ignore · — | Ignore · SFC | llm | HKSA financial innovation forum speech; general market commentary. |
| 30 Oct 2026 | SFC | 26PR178 | SFC welcomes appointments to Process Review Panel | Ignore · — | Ignore · SFC | llm | Process Review Panel appointments; routine. |
| 30 Oct 2026 | SFC | 26PR179 | Freezing orders against Lo Kai Bong and Major Success lifted in SFC’s proceedings following payment  | Ignore · — | Ignore · SFC | llm | Freezing orders lifted after payment; enforcement case outside GUM scope. |
| 30 Oct 2026 | SFC | 26EC70 | Circular to intermediaries HKEX annual rehearsal for trading system recovery | Ignore · — | Ignore · SFC | llm | HKEX trading-system recovery rehearsal; securities operations. |
| 02 Nov 2026 | IA | cbf695c9f3e2864390c7dc6f8a8a143dd90b42db | Insurance Authority highlights AI strategy to enhance protection and resilience at the Hong Kong Fin | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | llm | IA AI strategy at FinTech Week; informational Low on insurance supervision direction, no new duty. |
| 02 Nov 2026 | SFC | 26PR180 | SFC welcomes expanded use of China Government Bonds as margin collateral by HKEX | Ignore · — | Ignore · SFC | llm | China Government Bonds margin collateral; securities market operations. |
| 02 Nov 2026 | SFC | 26PR181 | New synopsis by Julia Leung: Panel remarks at Hong Kong FinTech Week 2026 | Ignore · — | Ignore · SFC | llm | FinTech Week panel synopsis; general market commentary. |
| 02 Nov 2026 | SFC | 26PR182 | SFC survey highlights wider AI adoption and challenges to responsible scaling | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | llm | SFC AI readiness survey of large licensed firms; relevant Low governance/cyber benchmark for GUM, no new duty. |
| 02 Nov 2026 | SFC | 26PR183 | New speech by Elisa Ng: Keynote at Hong Kong FinTech Week x StartmeupHK 2026 | Ignore · — | Ignore · SFC | llm | FinTech Week keynote speech; general market commentary. |
| 04 Nov 2026 | IA | 503ca90a7f7fc77c3565caf7758611bfea5c84b7 | Insurance Authority launches public consultation on review of annual fees and premium levy | Medium · Insurance & Benefits, IA | Medium · Insurance & Benefits, IA | llm | Public consultation on reviewing annual fees and premium levy; consultation affecting insurance-market costs. |
| 04 Nov 2026 | SFC | 26PR184 | New speech by Kelvin Wong: Welcome remarks at “Conversations with Global Investors” forum of 2026 Gl | Ignore · — | Ignore · SFC | llm | Global Investors forum welcome remarks; general market commentary. |
| 04 Nov 2026 | SFC | 26PR185 | Global Financial Leaders’ Investment Summit concludes with “Conversations with Global Investors” inv | Ignore · — | Ignore · SFC | llm | Global Financial Leaders summit recap; general market commentary. |
| 05 Nov 2026 | SFC | 26PR186 | New speech by Kelvin Wong: Keynote speech at PWMA Wealth Management Industry Summit 2026 | Ignore · — | Ignore · SFC | llm | Wealth-management summit keynote; general market commentary. |
| 06 Nov 2026 | SFC | 26EC71 | Circular on Clearing Amendment Rules | Ignore · — | Ignore · SFC | llm | Clearing Amendment Rules circular; securities clearing operations. |
| 06 Nov 2026 | SFC | 26PR187 | SFC concludes consultation on further restricting use of misleading names by unregulated entities to | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | llm | Consultation conclusions on restricting misleading entity names; branding/conduct benchmark for GUM; no new duty yet. |
| 09 Nov 2026 | SFC | 26PR188 | New speech by Kelvin Wong: Panel Chair’s Remarks at AFRC Regional Regulatory Forum 2026 | Ignore · — | Ignore · SFC | llm | AFRC regional forum speech; general market commentary. |
| 11 Nov 2026 | IA | 90875f8a8c6ca9595b1b33aee9f59ae75ee4663d | Insurance Authority bans Lim Ka Kit from being an insurance intermediary for nine months in a joint  | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | llm | Nine-month ban of an insurance intermediary in joint enforcement; individual conduct reminder, no new duty. |
| 11 Nov 2026 | SFC | 26PR189 | New speech by Kelvin Wong: Remarks at Forum of Firms’ Regional Audit Quality Symposium | Ignore · — | Ignore · SFC | llm | Audit quality symposium speech; outside GUM scope. |
| 12 Nov 2026 | IA | a1842f5cb3153a7c1b30755c2e0973df66f94436 | Insurance Authority hosts IAIS Annual Conference 2026 | Ignore · — | Ignore · IA | llm | IAIS conference hosting; event notice. |
| 12 Nov 2026 | SFC | 26PR190 | SFC and HKMA hosted industry seminar on opportunities in Hong Kong’s fast-evolving tokenisation ecos | Ignore · — | Ignore · SFC | llm | Tokenisation ecosystem seminar; outside GUM scope. |
| 12 Nov 2026 | SFC | 26PR191 | Trial date set for alleged failures to comply with SFC notices in relation to market manipulation in | Ignore · — | Ignore · SFC | llm | Trial date for market-manipulation notice compliance; outside GUM scope. |
| 13 Nov 2026 | IA | 300619a0b81257bb0eef9f241cd886678d5af5c7 | Asian Insurance Forum 2026 concludes with critical insights on achieving resilient growth | Ignore · — | Ignore · IA | llm | Asian Insurance Forum event recap. |
| 16 Nov 2026 | IA | 88eabafddcbe5faf07dc5fd608dc26da39c0a240 | Insurance Authority grants new authorization to the Hong Kong Shipowners Mutual Assurance Associatio | Ignore · — | Ignore · IA | llm | Routine authorization of a niche marine mutual insurer; no GUM client/benefits nexus. |
| 16 Nov 2026 | SFC | 26PR192 | New speech by Kelvin Wong: Keynote address at HKEX Offshore RMB Bond Index Launch Ceremony | Ignore · — | Ignore · SFC | llm | RMB bond index launch speech; general market commentary. |
| 16 Nov 2026 | SFC | 26PR193 | New speech by Kelvin Wong: Speech at China International Finance Forum · Hong Kong Summit | Ignore · — | Ignore · SFC | llm | China International Finance Forum speech; general market commentary. |
| 17 Nov 2026 | AMCM | 1449 | 第012/2024號違法行為程序｜對利害關係人聽證的公示通知 | Ignore · — | Ignore · AMCM | llm | Hearing notice for unauthorised currency-exchange business; outside GUM scope. |
| 17 Nov 2026 | SFC | 26PR195 | SFC bans Kim Chung Wan for life for serious misconduct | Ignore · — | Ignore · SFC | llm | Life ban of former securities broker; outside GUM scope. |
| 17 Nov 2026 | SFC | 26PR194 | SFC and Financial Markets Standards Board sign agreement to further dialogue on global market standa | Ignore · — | Ignore · SFC | llm | SFC/FMSB market-standards MoU; outside GUM scope. |
| 20 Nov 2026 | IA | 848866ce7fa257f17ca9c469d11194304fa15335 | Annual statistics of Hong Kong insurance industry in 2025 | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | llm | Annual insurance-industry statistics; borderline Low data release supporting GUM market/benefits benchmarking, no new duty. |
| 20 Nov 2026 | SFC | 26EC77 | Circular to Licensed Corporations, SFC-licensed Virtual Asset Service Providers and Associated Entit | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | llm | FATF high-risk/increased-monitoring statements relayed to SFC licensed firms; relevant Low AML/CFT benchmark for GUM controls. |
| 23 Nov 2026 | MPFA | /en/info-centre/press-releases/20261123 | MPFA Releases the September 2026 Issue of the Mandatory Provident Fund Schemes Statistical Digest Qu | Low · MPF, MPFA | Low · MPF, MPFA | llm | MPF Statistical Digest September 2026; Low data release supporting GUM MPF research/benchmarking. |
| 23 Nov 2026 | SFC | 26PR196 | New speech by Kelvin Wong: Remarks at ChinaAMC Offshore RMB Bond ETF Launch Ceremony | Ignore · — | Ignore · SFC | llm | RMB bond ETF launch speech; general market commentary. |
| 23 Nov 2026 | SFC | 26PR197 | SFC issues restriction notice to DA YUE Financial Group Limited | Ignore · — | Ignore · SFC | llm | Restriction notice to securities firm; outside GUM scope. |
| 24 Nov 2026 | SFC | 26PR198 | New speech by Kelvin Wong: Remarks at Listing Ceremony of the First Company under the New Uncertific | Ignore · — | Ignore · SFC | llm | Listing ceremony speech; general market commentary. |
| 25 Nov 2026 | MPFA | /en/info-centre/press-releases/20261125 | Phase One MPF Full Portability to commence on 21 December Trustees begin issuing notices to MPF sche | High · MPF, MPFA | High · MPF, MPFA | llm | Phase One MPF Full Portability commences 21 Dec 2026; employer mandatory-contribution benefits transferable; trustees issuing notices; high impact on GUM MPF transfer/member advice |
| 26 Nov 2026 | SFC | 26PR199 | New speech by Elisa Ng: Speech at the Capital Markets Hong Kong Forum 2026 | Ignore · — | Ignore · SFC | llm | Speech on capital markets/RMB internationalisation; outside GUM scope. |
| 26 Nov 2026 | SFC | 26PR200 | SFC obtains disqualification orders against three former directors of China Longevity Group Company  | Ignore · — | Ignore · SFC | llm | Director disqualification for listed-company misstatements; not MPF/insurance intermediary. |
| 27 Nov 2026 | AMCM | 1451 | 2026年第三季澳門綜合利率 | Ignore · — | Ignore · AMCM | llm | AMCM quarterly interest-rate statistic; outside GUM scope. |
| 27 Nov 2026 | AMCM | 1452 | 2026年6月證券投資調查結果 | Ignore · — | Ignore · AMCM | llm | Securities investment survey statistics; outside GUM scope. |
| 29 Nov 2026 | AMCM | 1453 | 兩家保險公司涉資料安全事故 金管局籲市民慎防詐騙 | Low · Insurance & Benefits, AMCM | Low · Insurance & Benefits, AMCM | llm | AMCM notice on data security incidents at two insurers; relevant to Macau group insurance servicing; informational, restates existing duties. |
| 30 Nov 2026 | MPFA | /en/-/media/files/supervision/mpf-intermediaries/circulars/cir-20261130-e.pdf | Heightening Vigilance Against Cybersecurity Risks and Continuously Strengthening Cybersecurity Resil | Medium · MPF, MPFA | Medium · MPF, ORSO, Insurance & Benefits, MPFA | llm | MPFA circular to intermediaries reiterating cybersecurity governance and incident reporting; guidance/expectations, no new deadline. |
| 30 Nov 2026 | SFC | 26PR201 | New speech by Elisa Ng: Speech at 2026 APIC Pension and Social Security Funds Summit | Low · MPF, ORSO, SFC | Low · MPF, ORSO, SFC | llm | SFC speech on private assets in pension portfolios; informational relevant to MPF/ORSO fund menus; no new duty. |
| 01 Dec 2026 | SFC | 26PR202 | New speech by Elisa Ng: Speech at AFA Executive Seminar | Ignore · — | Ignore · SFC | llm | Tokenisation keynote speech; general market commentary. |
| 02 Dec 2026 | IA | 6cf5eb703a5975339e83e0d24bd9d7a3ee3f1819 | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Low · MPF, Insurance & Benefits, IA, MPFA, SFC | Low · MPF, ORSO, Insurance & Benefits, IA, MPFA, SFC | llm | Joint HKMA/SFC/IA/MPFA scam warning after data breaches; informational awareness for GUM member communications; no new duty. |
| 02 Dec 2026 | MPFA | /en/info-centre/press-releases/20261202 | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Low · MPF, Insurance & Benefits, MPFA, IA, SFC | Low · MPF, ORSO, Insurance & Benefits, MPFA, SFC, IA | llm | MPFA copy of joint regulator scam warning (duplicate of IA/SFC cards); informational Low. |
| 02 Dec 2026 | SFC | 26PR203 | HKMA, SFC, IA and MPFA urge public to guard against scams and frauds following data breaches | Low · MPF, Insurance & Benefits, SFC, MPFA, IA | Low · MPF, ORSO, Insurance & Benefits, MPFA, IA, SFC | llm | SFC copy of joint regulator scam warning (duplicates IA 1 Dec item); informational Low, no new duty. |
| 02 Dec 2026 | SFC | 26EC81 | Circular to Licensed Corporations, SFC-licensed Virtual Asset Service Providers and Associated Entit | Low · MPF, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | llm | AML/CFT webinar materials for SFC licensed firms; useful compliance training resource (borderline Low), no new duty. |
| 03 Dec 2026 | MPFA | /en/info-centre/press-releases/20261203 | MPFA welcomes court ruling on unregistered MPF marketing | Medium · MPF, MPFA | Medium · MPF, MPFA | llm | Court ruling on unregistered MPF marketing; direct intermediary marketing/registration compliance precedent for GUM. |
| 03 Dec 2026 | AMCM | 1454 | 2026年10月貨幣及金融統計 | Ignore · — | Ignore · AMCM | llm | Monetary and financial statistics release. |
| 03 Dec 2026 | SFC | 26EC82 | Online Seminar on the Uncertificated Securities Market (USM) Regime | Ignore · — | Ignore · SFC | llm | Online seminar on USM regime for brokerage operations; event notice. |
| 04 Dec 2026 | SFC | 26PR204 | New speech by Rico Leung: Speech at the 10th Anniversary Ceremony of Shenzhen-Hong Kong Stock Connec | Ignore · — | Ignore · SFC | llm | Stock Connect anniversary speech; outside GUM scope. |
| 04 Dec 2026 | SFC | 26EC83 | Circular to intermediaries SFC and HKMA joint product survey 2026 | Ignore · — | Ignore · SFC | llm | SFC/HKMA joint product survey for Type 1/4 licensed firms; GUM not in scope. |
| 04 Dec 2026 | SFC | 26PR205 | SFC commences legal proceedings against former directors and senior management of Victory City Inter | Ignore · — | Ignore · SFC | llm | Legal proceedings against listed-company directors; outside GUM scope. |
| 06 Dec 2026 | MPFA | /en/info-centre/press-releases/20261206 | MPFA Chairman’s Blog - Global experts gather in Hong Kong to advance retirement protection | Low · MPF, MPFA | Low · MPF, MPFA | llm | Chairman's Blog on global retirement-protection experts; Low thought leadership. |
| 07 Dec 2026 | SFC | 26PR206 | New speech by Kelvin Wong: Keynote at CIMA Annual Dinner 2026 | Ignore · — | Ignore · SFC | llm | Corporate governance dinner keynote; outside GUM scope. |
| 07 Dec 2026 | SFC | 26PR207 | SFC welcomes first four Hong Kong ETF cross-listings in Malaysia | Ignore · — | Ignore · SFC | llm | ETF cross-listing milestone; outside GUM scope. |
| 07 Dec 2026 | SFC | 26PR208 | SFC suspends dealings in ContiOcean shares over suspected IPO rigging | Ignore · — | Ignore · SFC | llm | Trading suspension for suspected IPO rigging; outside GUM scope. |
| 08 Dec 2026 | IA | b90163cd3c04e235b72db8daf1a3c535702001c2 | Insurance Authority publishes report of a thematic study on mental health and insurance in Hong Kong | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | llm | IA thematic study on mental health and insurance; informational relevant to employee benefits, no new duty. |
| 08 Dec 2026 | MPFA | /en/info-centre/press-releases/20261208 | 2026 Global Forum on Private Pensions Opens | Low · MPF, MPFA | Low · MPF, MPFA | llm | Global Forum on Private Pensions opening; relevant Low pension-policy/retirement information. |
| 08 Dec 2026 | SFC | 26PR209 | Market Misconduct Tribunal bans Sir Dickson Poon from listed company management and securities tradi | Ignore · — | Ignore · SFC | llm | Market Misconduct Tribunal order against listed-company director; outside GUM scope. |
| 09 Dec 2026 | IA | e69cd0b9754e0c3f8fde07239805758b6ddd3570 | Insurance Authority publishes its Annual Report 2025-26 | Ignore · — | Ignore · IA | llm | Annual report publication; routine. |
| 09 Dec 2026 | MPFA | /en/info-centre/press-releases/20261209 | MPFA Executive Director (Policy) elected as a Vice President of International Organisation of Pensio | Ignore · — | Ignore · MPFA | llm | IOPS vice-president election; routine. |
| 09 Dec 2026 | SFC | 26PR211 | New speech by Kelvin Wong: Panel Moderator’s Remarks at 2026 Global Forum on Private Pensions | Low · MPF, ORSO, SFC | Low · MPF, ORSO, SFC | llm | SFC chairman speech at Global Forum on Private Pensions on retirement outcomes/market infrastructure; relevant Low informational. |
| 09 Dec 2026 | SFC | 26PR210 | SFC bans Xu Tao for 21 months | Ignore · — | Ignore · SFC | llm | SFC ban of individual licensed representative at an asset manager; no MPF/insurer nexus or new GUM duty. |
| 10 Dec 2026 | MPFA | /en/info-centre/press-releases/20261210 | About 100 pension supervisors and regulators around the world participate in thematic workshop on eM | Ignore · — | Low · MPF, MPFA | llm | eMPF workshop for overseas pension supervisors; event notice. |
| 10 Dec 2026 | SFC | 26PR212 | New speech by Kelvin Wong: Speech at the ceremony of HKEJ’s Listed Company Awards of Excellence 2026 | Ignore · — | Ignore · SFC | llm | Listed-company awards speech; routine. |
| 11 Dec 2026 | SFC | 26EC84 | Circular to intermediaries Infrastructure migration of HKEX Access Management Portal for ECP | Ignore · — | Ignore · SFC | llm | HKEX Access Management Portal migration for securities HKIDR reporting; outside GUM scope. |
| 11 Dec 2026 | AMCM | 1458 | 金管局籲居民提高警覺防詐騙 | Low · Insurance & Benefits, AMCM | Low · Insurance & Benefits, AMCM | llm | AMCM public fraud/cyber alert affecting financial institutions; relevant awareness for Macau benefits servicing; no new duty. |
| 11 Dec 2026 | AMCM | 1457 | “過數易”下週一新增人民幣服務 本澳快速支付系統邁入三幣並行新階段 | Ignore · — | Ignore · AMCM | llm | Faster Payment System service update; not insurance/pension. |
| 11 Dec 2026 | AMCM | 1461 | 澳門金管局赴聖多美和普林西比出席ASEL會員大會及年會 分享澳門保險業發展及強制車險數碼監管創新經驗 | Ignore · — | Ignore · AMCM | llm | Conference attendance and motor-insurance experience sharing. |
| 14 Dec 2026 | MPFA | /-/media/files/information-centre/legislation-and-regulations/circulars/orso/20261214/heightening-vigilance-against-cybersecurity-risks-and-continuously-strengthening-cybersecurity-resil.pdf | Heightening Vigilance Against Cybersecurity Risks and Continuously Strengthening Cybersecurity Resil | Medium · ORSO, MPFA | Medium · ORSO, MPFA | llm | MPFA ORSO circular to scheme administrators on cybersecurity, AI risks and incident notification; relevant to GUM's ORSO advisory. |
| 15 Dec 2026 | AMCM | 1462 | 2026年10月物業按揭貸款統計 | Ignore · — | Ignore · AMCM | llm | Property mortgage loan statistics. |
| 15 Dec 2026 | AMCM | 1463 | 2026年11月外匯儲備數字及澳匯指數 | Ignore · — | Ignore · AMCM | llm | Foreign exchange reserves and Pataca index statistics. |
| 15 Dec 2026 | SFC | 26EC86 | Circular to licensed corporations, SFC-licensed virtual asset service providers and associated entit | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | llm | SFC circular on client data protection and breach handling; relevant benchmark for GUM client-data controls; no direct GUM duty. |
| 15 Dec 2026 | SFC | 26PR213 | SFC bans Pun Ko Fung for life for serious misconduct | Ignore · — | Ignore · SFC | llm | Life ban of former securities broker responsible officer; outside GUM scope. |
| 17 Dec 2026 | AMCM | 1464 | 慎防涉及手機近場通訊（NFC）功能的詐騙 | Ignore · — | Ignore · AMCM | llm | General NFC scam warning; not specific to insurance/pension. |
| 17 Dec 2026 | SFC | 26PR214 | SFC shares latest data on Hong Kong’s 2026 markets | Ignore · — | Ignore · SFC | llm | SFC quarterly market statistics/report; general market data. |
| 18 Dec 2026 | MPFA | /en/-/media/files/information-centre/legislation-and-regulations/guidelines/brief-for-website/dec-2026/brief_for_website.pdf | Latest Changes to MPF Guidelines (December 2026) | High · MPF, MPFA | High · MPF, MPFA | llm | Revised MPF Guidelines IV.3/VI.2/VI.3 and Code on Disclosure for Phase One Full Portability, effective 18/21 Dec 2026; direct intermediary conduct/annual-return/transfer/disclosure |
| 18 Dec 2026 | SFC | 26PR215 | New speech by Elisa Ng: Keynote address at Hong Kong REITS Association Seminar | Ignore · — | Ignore · SFC | llm | REIT market keynote speech; outside GUM scope. |
| 18 Dec 2026 | SFC | 26PR216 | SFC welcomes Process Review Panel Report 2025-26 | Ignore · — | Ignore · SFC | llm | SFC Process Review Panel report on internal case handling; no new duty. |
| 19 Dec 2026 | AMCM | 1465 | 中國人民銀行委任葡語國家人民幣清算行 | Ignore · — | Ignore · AMCM | llm | RMB clearing bank appointment; outside GUM scope. |
| 21 Dec 2026 | MPFA | /en/info-centre/press-releases/20261221 | MPFA Chairman welcomes appointment of Chief Executive Officer of eMPF Platform Company Limited | Ignore · — | Ignore · MPFA | llm | eMPF CEO appointment; routine. |
| 21 Dec 2026 | SFC | 26EC87 | Circular to intermediaries, SFC-licensed virtual asset service providers and associated entities – R | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | llm | SFC cyber incident reporting circular addressed to SFC licensed/registered firms; GUM is not SFC-licensed, so industry benchmark only, not a direct High obligation. |
| 21 Dec 2026 | SFC | 26EC88 | Circular to licensed virtual asset service providers, associated entities and licensed corporations  | Ignore · — | Ignore · SFC | llm | Virtual-asset client withdrawal safeguards for licensed VA firms; outside GUM scope. |
| 21 Dec 2026 | SFC | 26EC89 | Circular to licensed corporations – Safeguarding internet trading systems, monitoring client transac | Ignore · — | Ignore · SFC | llm | Internet trading system safeguards for licensed corporations; outside GUM scope. |
| 21 Dec 2026 | SFC | 26PR217 | SFC issues comprehensive guidance to strengthen cybersecurity resilience of financial industry | Low · MPF, ORSO, Insurance & Benefits, SFC | Low · MPF, ORSO, Insurance & Benefits, SFC | llm | SFC cybersecurity guidance for licensed firms; sector guidance/benchmark, no direct obligation for GUM; relevant Low. |
| 23 Dec 2026 | IA | d8d18bc57fa07e950fc9cb1950020723c21ee605 | Insurance Authority urges industry stakeholders to maintain vigilance | Low · Insurance & Benefits, IA | Low · Insurance & Benefits, IA | llm | IA general vigilance notice to industry; Low awareness, no new obligation. |
| 23 Dec 2026 | MPFA | /en/info-centre/press-releases/20261223 | eMPF Company receives two awards in recognition of excellence and contributions in project managemen | Ignore · — | Ignore · MPFA | llm | eMPF company awards; routine. |
| 23 Dec 2026 | AMCM | 1466 | “反詐程式”資料庫預警提示 延伸至“跨境支付通” 司警局與金管局深化協作 築牢跨境資金安全防線 | Ignore · — | Ignore · AMCM | llm | Cross-border payment anti-scam notice; outside GUM scope. |
| 23 Dec 2026 | AMCM | 1467 | 債券通“南向通”輻射澳門債券市場正式啓動 | Ignore · — | Ignore · AMCM | llm | Bond Connect market infrastructure news; outside GUM scope. |
| 23 Dec 2026 | SFC | 26EC76 | Circular on examination requirements for licensed individuals engaging in virtual asset-related acti | Ignore · — | Ignore · SFC | llm | Examination requirements for SFC-licensed individuals in virtual-asset activities; outside GUM's MPF/ORSO/benefits scope. |
| 24 Dec 2026 | IA | 3d9d434ce508fdcfa98a7ed5bbbaeea79dcc404a | Appointments to Insurance Authority announced (Government press release) | Ignore · — | Ignore · IA | llm | Board appointment announcement; routine. |
| 24 Dec 2026 | IA | a6bb63fa9c5693872d8f050c6290610d8a446640 | Insurance Authority welcomes appointments of Non-Executive Directors | Ignore · — | Ignore · IA | llm | Board appointment announcement; routine. |
