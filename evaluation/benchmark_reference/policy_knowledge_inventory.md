# SchoolAssist AI — Policy Knowledge Inventory

## Scope and evidence convention

This inventory covers all 15 supplied policies (96 original PDF pages). The CSV companion contains 116 evidence-linked records: 86 policy-specific rule/procedure records and 30 records for repeated generic boilerplate (two repeated blocks per policy). Evidence is copied from the corresponding original PDF page, excluding the repeated boilerplate when the entry is policy-specific.

- Stable source key: `document_id` from the original policy.
- Page key: original PDF page number, starting at 1.
- Section key: printed section/subsection heading where available.
- No vector database chunk IDs are used.
- Where the source does not state a fact, the inventory marks it `Not specified in the supplied documents`.
- Generic repeated boilerplate is identified separately and must not be treated as a specific operational rule without confirming its scope.

## Document register and policy purpose

| Document ID | Title | Pages | Applies to | Policy owner | Documented subject/purpose |
|---|---|---|---|---|---|
| RIS-SH-2026 | Student Handbook | 10 | All Students (Grades 1–12), Parents & Staff | Principal's Office | School mission, daily schedule, uniform/ID, attendance summary, academic integrity, clubs, facilities, clinic and drills |
| RIS-ATT-2026 | Student Attendance Policy | 7 | All Students (Grades 1–12), Parents, Faculty & Attendance Office | Vice Principal (Student Affairs) | Attendance recording, punctuality, absence categories, 85% threshold, truancy and catch-up |
| RIS-LV-2026 | Student Leave Policy | 6 | All Students (Grades 1–12), Parents, Registrar & Attendance Office | Attendance & Student Affairs Office | Leave request channels, categories, notice/documentation/approvers, exam-window leave and re-entry |
| RIS-EX-2026 | Examination and Assessment Policy | 7 | All Students (Grades 1–12), Faculty, Exam Invigilators & Parents | Office of Academics & Examinations | Assessment weights, grading scale, exam hall conduct, accommodations, malpractice, make-up exams and grade appeals |
| RIS-AR-2026 | Academic Rules and Regulations | 6 | All Students (Grades 1–12), Faculty, Counselors & Registrar | Vice Principal (Academics) & Registrar | Curriculum credits, promotion, transfer credits, residency, honors and probation |
| RIS-CC-2026 | Student Code of Conduct | 6 | All Students (Grades 1–12), Parents & Faculty | Vice Principal (Student Affairs) | Respect, bullying/harassment, prohibited items, campus/bus conduct and mobile phones |
| RIS-DP-2026 | Disciplinary Procedures Policy | 5 | All Students (Grades 1–12), Parents, Faculty & Administration | Vice Principal (Student Affairs) & Principal | Progressive discipline, four-tier matrix, sanctions, right to be heard and appeals |
| RIS-WS-2026 | Student Welfare and Safeguarding Policy | 7 | All Faculty, Staff, Volunteers, Contractors & Leadership | Designated Safeguarding Lead (DSL) | Child protection, immediate reporting, clinic/medications/allergies, counseling/IEPs and safer recruitment |
| RIS-TSH-2026 | Teacher and Staff Handbook | 7 | All Faculty, Administrative Staff, Support Personnel & Leadership | Human Resources Office & Principal's Office | Staff contacts, working hours, duties, grading deadlines, leave, payroll, PD funding and resignation notice |
| RIS-ADM-2026 | Admissions and Enrollment Policy | 6 | Prospective Applicants (Grades 1–12), Current Families & Registrar | Office of Admissions & Registrar | Age placement, application windows/packet, priority tiers, offer acceptance, deposit and withdrawal |
| RIS-FP-2026 | School Fees and Payment Policy | 5 | All Enrolled & Admitted Families, Finance Office & Registrar | Office of Finance & Business Operations (CFO) | Tuition/fees, payment schedules, late penalties/holds, sibling discounts, scholarships and refunds |
| RIS-IT-2026 | IT and Acceptable Use Policy | 6 | All Students (Grades 1–12), Faculty, Staff & Campus Guests | Office of IT & CISO | Managed devices, network filtering, passwords/MFA, assignment AI tiers, privacy and incident reporting |
| RIS-TR-2026 | School Transport and Bus Safety Policy | 6 | All Registered Bus Riders, Parents, Drivers & Monitors | Transport & Campus Operations Office | Bus zones/fees, Grade 1–5 release, conduct/sanctions, fleet safety and weather delay communications |
| RIS-HS-2026 | Health Safety and Emergency Policy | 6 | All Students, Faculty, Staff, Contractors & Visitors | Campus Safety & Facilities Office | Visitor access, emergency alert codes, evacuation, AED/EMS and family reunification |
| RIS-PCE-2026 | Parent and Community Engagement Policy | 6 | All Parents, Guardians, Volunteers, Alumni & Staff | Office of Communications & Community Relations | Parent communication/conferences, volunteering/vetting, privacy/photography and complaint ladder |

## Inventory coverage

The CSV includes, for each identified rule/procedure:
- Document ID and title.
- Original PDF page.
- Policy section.
- Exact page evidence.
- Concise rule explanation.
- Relevant roles.
- Conditions/exceptions.
- Related policy IDs.

## Key cross-document dependencies

| Source document | Related document | Relationship |
|---|---|---|
| RIS-SH-2026 | RIS-ATT-2026 | Handbook attendance minimum and summary defer to detailed attendance rules. |
| RIS-SH-2026 | RIS-LV-2026 | Handbook says planned/medical absences must follow Student Leave Policy. |
| RIS-SH-2026 | RIS-EX-2026 | Formal examination rules, make-up eligibility and appeals are governed by Examination Policy. |
| RIS-SH-2026 | RIS-IT-2026 | Academic honesty and generative AI use are cross-referenced. |
| RIS-SH-2026 | RIS-DP-2026 | Academic honesty/behavior breaches are addressed through discipline policy. |
| RIS-SH-2026 | RIS-WS-2026 | Clinic, medication and allergy provisions cross-reference welfare policy. |
| RIS-SH-2026 | RIS-HS-2026 | Fire, lockdown and weather shelter drills follow emergency policy. |
| RIS-ATT-2026 | RIS-LV-2026 | Excused absence categories and formal leave approvals depend on leave policy. |
| RIS-ATT-2026 | RIS-TR-2026 | Official bus breakdown/traffic/weather delay receives Present (Bus Delay) status. |
| RIS-ATT-2026 | RIS-DP-2026 | Tardiness and truancy interventions include disciplinary levels. |
| RIS-ATT-2026 | RIS-EX-2026 | 85% attendance affects final examination eligibility. |
| RIS-LV-2026 | RIS-EX-2026 | Medical exemption documentation and exam-week leave connect to make-up exam rules. |
| RIS-EX-2026 | RIS-AR-2026 | Assessment grading and passing thresholds relate to promotion and academic rules. |
| RIS-EX-2026 | RIS-IT-2026 | Unauthorized AI use during examinations and assignment AI tiers require coordinated interpretation. |
| RIS-EX-2026 | RIS-DP-2026 | Exam malpractice is escalated under disciplinary procedures. |
| RIS-EX-2026 | RIS-WS-2026 | Exam accommodations rely on welfare/IEP support context. |
| RIS-AR-2026 | RIS-ATT-2026 | Promotion requires 85% attendance; attendance policy gives detailed threshold. |
| RIS-AR-2026 | RIS-ADM-2026 | Transfer-credit residency requirement references admissions policy. |
| RIS-AR-2026 | RIS-FP-2026 | Academic policy cross-references fee policy; specific relationship beyond general coordination not elaborated. |
| RIS-CC-2026 | RIS-DP-2026 | Conduct violations are classified and sanctioned under disciplinary policy. |
| RIS-CC-2026 | RIS-IT-2026 | Digital citizenship, phones and network use are detailed in IT policy. |
| RIS-CC-2026 | RIS-TR-2026 | Bus conduct and prohibited substances extend to school transport. |
| RIS-CC-2026 | RIS-WS-2026 | Bullying, harassment and safeguarding concerns connect to welfare procedures. |
| RIS-DP-2026 | RIS-IT-2026 | VPN/filter bypass is classified as Level 3 in IT policy and sanctions are in discipline matrix. |
| RIS-DP-2026 | RIS-TR-2026 | Bus conduct sanctions may be escalated for Level 3/4 review. |
| RIS-WS-2026 | RIS-HS-2026 | Medical emergencies, AED/EMS and crisis response connect to safeguarding/welfare. |
| RIS-WS-2026 | RIS-PCE-2026 | Volunteer safeguarding vetting and parent/community volunteering overlap. |
| RIS-WS-2026 | RIS-TSH-2026 | Employee safeguarding training and staff obligations connect to staff handbook. |
| RIS-WS-2026 | RIS-IT-2026 | Cyberbullying, privacy and incident response overlap with acceptable-use policy. |
| RIS-TSH-2026 | RIS-EX-2026 | Teacher grade turnaround deadlines explicitly refer to exam policy. |
| RIS-ADM-2026 | RIS-AR-2026 | Admission/transfer residency requirements coordinate with academic rules. |
| RIS-ADM-2026 | RIS-FP-2026 | Application fee, seat deposit and withdrawal refund provisions overlap with finance policy. |
| RIS-FP-2026 | RIS-TR-2026 | Bus fee refund timing is tied to fee policy. |
| RIS-IT-2026 | RIS-DP-2026 | Network filter bypass and unauthorized AI use link to disciplinary tiers. |
| RIS-TR-2026 | RIS-ATT-2026 | Bus delay exceptions affect attendance recording. |
| RIS-HS-2026 | RIS-TR-2026 | Campus emergency procedures and bus fleet/weather delays relate to transport safety. |
| RIS-PCE-2026 | RIS-WS-2026 | Volunteer briefing/background checks cross-reference safeguarding. |
| RIS-PCE-2026 | RIS-HS-2026 | Volunteer/visitor check-in requirements cross-reference visitor access. |
| RIS-PCE-2026 | RIS-TSH-2026 | Parent email response standards are staff communication expectations. |

## Important reading note

Several policies cross-reference each other, and some rules cannot be answered safely from one document alone. In particular, attendance/leave/exam eligibility, academic promotion, disciplinary classification, safeguarding, fee/deposit/refund handling and volunteer vetting require cross-document retrieval. The cross-document CSV is the machine-readable relationship register.


## Rule-by-rule summary

## RIS-SH-2026 — Student Handbook

**Scope:** School mission, daily schedule, uniform/ID, attendance summary, academic integrity, clubs, facilities, clinic and drills  
**Policy owner:** Principal's Office  
**Cross-references:** RIS-ATT-2026; RIS-EX-2026; RIS-CC-2026; RIS-DP-2026; RIS-WS-2026

- **1.2 Core Values & Community Standards (PDF p.3)** — Students are expected to demonstrate honesty, kindness, care for facilities and participation in school life.  
  Roles: Students. Conditions/exceptions: Grades 1–12. Related: RIS-CC-2026
- **2.1 Instructional Day (PDF p.4)** — School day and permitted campus arrival/departure windows are defined.  
  Roles: Students, parents/guardians, staff. Conditions/exceptions: After-school departure exception for registered supervised clubs or athletics.. Related: Not specified.
- **2.1 Instructional Day — Daily schedule (PDF p.4)** — Daily timetable specifies arrival/homeroom and class blocks.  
  Roles: Students, teachers, Attendance Office. Conditions/exceptions: Arrival/homeroom block starts 7:30 AM; attendance logged by 8:00 AM.. Related: RIS-ATT-2026
- **3.1 School Uniform Expectations (PDF p.5)** — Approved uniform is required during instructional hours and school-sponsored events.  
  Roles: Students, parents/guardians, staff. Conditions/exceptions: Athletic kits permitted only on scheduled PE days.. Related: RIS-DP-2026
- **3.2 Student Photo ID Badges (PDF p.5)** — Grades 6–12 must visibly wear photo ID on campus.  
  Roles: Students, campus staff. Conditions/exceptions: Applies to Grades 6–12.. Related: RIS-HS-2026
- **4.1 Minimum Attendance Requirement (PDF p.6)** — Minimum 85% term attendance is required for promotion and final exam eligibility.  
  Roles: Students, parents/guardians, Attendance Office, academic leadership. Conditions/exceptions: Per term in this handbook; detailed attendance policy uses every course each semester.. Related: RIS-ATT-2026, RIS-AR-2026
- **4.2 Early Dismissal (PDF p.6)** — Early departure requires parent/guardian sign-out at Main Office and valid photo ID.  
  Roles: Students, parents/guardians, Main Office. Conditions/exceptions: During school hours.. Related: RIS-HS-2026
- **5.1 Grading & Examinations (PDF p.7)** — Quarterly progress reporting is through SIS/Parent Portal; detailed exam procedures are in RIS-EX-2026.  
  Roles: Students, parents/guardians, teachers. Conditions/exceptions: Formal exam procedures are governed by RIS-EX-2026.. Related: RIS-EX-2026
- **6.1 Co-Curricular Participation (PDF p.8)** — Athletics participation requires GPA of at least 2.50 and clean disciplinary standing.  
  Roles: Students, athletics staff. Conditions/exceptions: Applies to students participating in athletics.. Related: RIS-DP-2026
- **7.1 Library & Learning Commons (PDF p.9)** — Library hours and borrowing limit/period are specified.  
  Roles: Students, Library staff. Conditions/exceptions: Up to 4 books; 14-day loan.. Related: Not specified.
- **7.2 Cafeteria Services (PDF p.9)** — Outside nut products are restricted on campus/cafeteria context to protect students with severe allergies.  
  Roles: Students, parents/guardians, cafeteria staff. Conditions/exceptions: The document says outside nut products; broader food restrictions are not specified.. Related: RIS-WS-2026
- **8.1 School Health Clinic (PDF p.10)** — Clinic staffing hours/location and prescription storage requirements are stated.  
  Roles: Students, parents/guardians, registered nurse. Conditions/exceptions: Prescription medication storage requires signed parent and physician authorization.. Related: RIS-WS-2026
- **8.2 Safety & Emergency Drills (PDF p.10)** — Fire, lockdown and weather shelter drills occur each term.  
  Roles: Students, faculty, staff. Conditions/exceptions: Each term.. Related: RIS-HS-2026

## RIS-ATT-2026 — Student Attendance Policy

**Scope:** Attendance recording, punctuality, absence categories, 85% threshold, truancy and catch-up  
**Policy owner:** Vice Principal (Student Affairs)  
**Cross-references:** RIS-LV-2026; RIS-EX-2026; RIS-DP-2026

- **1.2 SIS Recording Requirement (PDF p.3)** — Teachers record attendance within 10 minutes of each class period; discrepancies reported within 24 hours.  
  Roles: Teachers, Attendance Office. Conditions/exceptions: Per class period; discrepancy deadline 24 hours.. Related: Not specified.
- **2.1 Morning Arrival & Sign-In (PDF p.4)** — Students arriving after 8:00 AM must obtain a late pass at Main Gate Security Desk.  
  Roles: Students, Main Gate Security Desk. Conditions/exceptions: After 8:00 AM.. Related: RIS-SH-2026
- **2.1 Morning Arrival & Sign-In — Tardy escalation (PDF p.4)** — Progressive intervention thresholds are 3, 5 and 8+ unexcused tardies per term.  
  Roles: Students, parents/guardians, Homeroom Advisor, Attendance Office. Conditions/exceptions: Counts are per term; 5 tardies includes Level 1 detention under RIS-DP-2026.. Related: RIS-DP-2026
- **3.1 Categories of Absence (PDF p.5)** — Lists excused and unexcused absence examples.  
  Roles: Students, parents/guardians, Attendance Office. Conditions/exceptions: Excused examples are documented/approved; vacations during instructional weeks and oversleeping are unexcused.. Related: RIS-LV-2026
- **4.1 The 85% Promotion & Exam Rule (PDF p.6)** — At least 85% attendance in every course each semester is required; below threshold triggers formal Attendance Review Panel.  
  Roles: Students, Vice Principal (Academics), Attendance Office. Conditions/exceptions: Every course each semester; consequence stated is panel review, while eligibility requirement is stated for exams and promotion.. Related: RIS-SH-2026, RIS-AR-2026
- **4.2 Truancy & Skipping Class (PDF p.6)** — Unauthorized departure or skipping class is truancy, with immediate parent notification and Level 2 referral.  
  Roles: Students, parents/guardians, school administration. Conditions/exceptions: Applies to leaving campus without permission or skipping assigned class.. Related: RIS-DP-2026
- **5.1 School Bus Delays (PDF p.7)** — Official school-bus delay from breakdown, traffic disruption or severe weather is recorded as Present (Bus Delay) without penalty.  
  Roles: Students, Attendance Office, transport staff. Conditions/exceptions: Must be an official RIS school bus delay.. Related: RIS-TR-2026
- **5.2 Academic Catch-Up (PDF p.7)** — Catch-up time is one school day for each day missed.  
  Roles: Students, teachers. Conditions/exceptions: Applies to excused absences.. Related: RIS-EX-2026, RIS-LV-2026

## RIS-LV-2026 — Student Leave Policy

**Scope:** Leave request channels, categories, notice/documentation/approvers, exam-window leave and re-entry  
**Policy owner:** Attendance & Student Affairs Office  
**Cross-references:** RIS-ATT-2026; RIS-EX-2026; RIS-SH-2026

- **1.1 Policy Overview (PDF p.3)** — Formal student leave notices are submitted through Parent Portal or Form RIS-LV-01.  
  Roles: Parents/guardians, Registrar, Attendance Office. Conditions/exceptions: Applies to student leave notices.. Related: RIS-ATT-2026
- **2.1 Approved Leave Types — Medical/Sick (1–2 days) (PDF p.4)** — 1–2 day medical/sick leave notice is due by 8:00 AM same day via Parent Portal note; Attendance Office is approver.  
  Roles: Parents/guardians, Attendance Office. Conditions/exceptions: 1–2 days.. Related: RIS-ATT-2026
- **2.1 Approved Leave Types — Extended Medical (PDF p.4)** — For medical leave of 3+ days, submit signed physician certificate as soon as known; School Nurse & VP Affairs are approvers.  
  Roles: Parents/guardians, School Nurse, Vice Principal (Affairs). Conditions/exceptions: 3 or more days.. Related: RIS-WS-2026
- **2.1 Approved Leave Types — Planned/Religious (PDF p.4)** — Planned/religious leave requires five school days' advance notice and written request; VP Affairs approves.  
  Roles: Parents/guardians, Vice Principal (Affairs). Conditions/exceptions: 5 school days prior.. Related: RIS-ATT-2026
- **2.1 Approved Leave Types — Bereavement/Family Emergency (PDF p.4)** — Bereavement/family emergency requires immediate phone/email notice and parent confirmation letter; Principal or VP Affairs approves.  
  Roles: Parents/guardians, Principal, Vice Principal (Affairs). Conditions/exceptions: Immediate notice; confirmation letter.. Related: RIS-ATT-2026
- **3.1 Blackout Periods (PDF p.5)** — Non-emergency planned leave is discouraged during exam weeks; medical exemption certificate due within 48 hours after missed paper.  
  Roles: Students, parents/guardians, school administration. Conditions/exceptions: Medical exemption; 48-hour submission window.. Related: RIS-EX-2026
- **4.1 Absences Exceeding 15 School Days (PDF p.6)** — More than 15 consecutive school days absent for hospitalization/relocation requires re-entry plan before full schedule.  
  Roles: Students, parents/guardians, School Counselor, Division Coordinator. Conditions/exceptions: More than 15 consecutive school days; hospitalization or relocation.. Related: Not specified.

## RIS-EX-2026 — Examination and Assessment Policy

**Scope:** Assessment weights, grading scale, exam hall conduct, accommodations, malpractice, make-up exams and grade appeals  
**Policy owner:** Office of Academics & Examinations  
**Cross-references:** RIS-AR-2026; RIS-ATT-2026; RIS-IT-2026; RIS-DP-2026

- **1.1 Balanced Evaluation (PDF p.3)** — Assessment weighting is 40% formative and 60% summative.  
  Roles: Students, teachers, academic leadership. Conditions/exceptions: Summative includes mid-term/final examinations or projects.. Related: RIS-AR-2026
- **1.1 Balanced Evaluation — Grading scale (PDF p.3)** — Grading table maps percentage bands to letter grades and GPA points.  
  Roles: Students, teachers, parents/guardians. Conditions/exceptions: F is below 60%; D is 60–69%.. Related: RIS-AR-2026
- **2.1 Prohibited Items (PDF p.4)** — Lists prohibited exam-hall items and silence requirement.  
  Roles: Students, Chief Invigilator, exam invigilators. Conditions/exceptions: During examination hall attendance.. Related: RIS-IT-2026
- **2.2 Arrival & Late Entry (PDF p.4)** — Late candidates over 30 minutes need written VP Academics approval to be seated.  
  Roles: Students, Vice Principal (Academics), Chief Invigilator. Conditions/exceptions: More than 30 minutes after exam begins.. Related: Not specified.
- **3.1 Inclusive Testing Support (PDF p.5)** — Documented learning/medical needs may qualify for extended time, quiet room or assistive technology.  
  Roles: Students, academic staff, accommodation support staff. Conditions/exceptions: IEP/504/Accommodation Plan; approval before exam window; approval authority not specified in this section.. Related: RIS-WS-2026
- **4.1 Consequences (PDF p.6)** — Specified exam malpractice results in zero, parent notification and disciplinary escalation.  
  Roles: Students, parents/guardians, teachers, exam staff, school administration. Conditions/exceptions: During examinations; unauthorized AI use is specified.. Related: RIS-DP-2026, RIS-IT-2026
- **5.1 Eligibility for Make-Up Testing (PDF p.7)** — Make-up exams are limited to three documented grounds; unexcused final-exam absence earns zero.  
  Roles: Students, parents/guardians, teachers, exam office. Conditions/exceptions: Medical emergencies, bereavement, approved school representation.. Related: RIS-LV-2026
- **5.2 Grade Review Requests (PDF p.7)** — Written grade appeal for clerical/grading error due within five school days of report publication to Department Head.  
  Roles: Families, Department Head. Conditions/exceptions: Only clerical or grading error is specified.. Related: Not specified.

## RIS-AR-2026 — Academic Rules and Regulations

**Scope:** Curriculum credits, promotion, transfer credits, residency, honors and probation  
**Policy owner:** Vice Principal (Academics) & Registrar  
**Cross-references:** RIS-EX-2026; RIS-ADM-2026; RIS-FP-2026

- **1.1 College-Preparatory Pathways (PDF p.3)** — High school credit structure totals 24 credits; subject area allocations specified.  
  Roles: High School students, Registrar, academic leadership. Conditions/exceptions: Grades 9–12; 10.0 credits category includes PE, CS and 40 service hours.. Related: RIS-ADM-2026
- **2.1 Promotion Criteria (PDF p.4)** — Promotion requires at least 60% in core subjects and 85% attendance; summer recovery may be available for 1–2 failed core courses.  
  Roles: Students, teachers, academic leadership. Conditions/exceptions: Summer credit recovery is stated for 1–2 failed core courses; approval required.. Related: RIS-ATT-2026, RIS-EX-2026
- **3.1 Transferring to RIS (PDF p.5)** — Transfer credit cap is 18 of 24 credits; final two semesters (Grade 12) must be completed in residence.  
  Roles: Incoming High School transfer students, Registrar. Conditions/exceptions: High School transfer students; diploma requirement.. Related: RIS-ADM-2026
- **4.1 Honor Roll & Dean's List (PDF p.6)** — Defines semester GPA thresholds for Honor Roll and Principal's Distinction.  
  Roles: Students, academic leadership. Conditions/exceptions: Semester GPA thresholds.. Related: Not specified.
- **4.2 Academic Probation (PDF p.6)** — GPA below 2.00 triggers one-semester probation and weekly counselor check-ins.  
  Roles: Students, School Counselor, academic leadership. Conditions/exceptions: Semester GPA below 2.00.. Related: Not specified.

## RIS-CC-2026 — Student Code of Conduct

**Scope:** Respect, bullying/harassment, prohibited items, campus/bus conduct and mobile phones  
**Policy owner:** Vice Principal (Student Affairs)  
**Cross-references:** RIS-DP-2026; RIS-IT-2026; RIS-TR-2026; RIS-WS-2026

- **1.1 Expected Student Conduct (PDF p.3)** — Sets baseline student conduct expectations.  
  Roles: Students, parents/guardians, faculty. Conditions/exceptions: All students.. Related: RIS-DP-2026
- **2.1 Zero-Tolerance Framework (PDF p.4)** — Bullying types, discrimination and reporter retaliation are prohibited; investigation within 48 hours.  
  Roles: Students, parents/guardians, faculty, school administration. Conditions/exceptions: Includes physical, verbal, relational, cyberbullying; 48-hour investigation target.. Related: RIS-DP-2026, RIS-WS-2026
- **3.1 Prohibited Items & Substances (PDF p.5)** — Lists prohibited items/substances across campus, buses and school events.  
  Roles: Students, parents/guardians, faculty, transport staff. Conditions/exceptions: Applies on campus, buses and school-sponsored events.. Related: RIS-TR-2026, RIS-DP-2026
- **4.1 Phone-Free Instructional Hours (PDF p.6)** — Phones must be powered off and stored during instructional hours unless teacher-authorized academic use.  
  Roles: Students, teachers. Conditions/exceptions: Instructional hours 8:00 AM–2:55 PM; explicit teacher authorization exception.. Related: RIS-IT-2026

## RIS-DP-2026 — Disciplinary Procedures Policy

**Scope:** Progressive discipline, four-tier matrix, sanctions, right to be heard and appeals  
**Policy owner:** Vice Principal (Student Affairs) & Principal  
**Cross-references:** RIS-CC-2026; RIS-IT-2026; RIS-TR-2026; RIS-EX-2026

- **1.1 Philosophy (PDF p.3)** — Discipline uses fair, consistent, proportionate and restorative approach.  
  Roles: Students, parents/guardians, faculty, administration. Conditions/exceptions: Purpose is accountability, repairing harm and safety.. Related: RIS-CC-2026
- **2.1 Classification of Offenses (PDF p.4)** — Four-tier matrix maps example infractions to severity levels.  
  Roles: Students, parents/guardians, faculty, school administration. Conditions/exceptions: Examples are described as example infractions, not exhaustive lists.. Related: RIS-CC-2026, RIS-IT-2026, RIS-TR-2026
- **2.1 Typical Sanctions (PDF p.4)** — Typical sanctions are tiered by severity.  
  Roles: Students, parents/guardians, faculty, Principal, Board. Conditions/exceptions: Typical response; Level 4 includes expulsion review.. Related: Not specified.
- **3.1 Right to Be Heard (PDF p.5)** — Students must be allowed to provide written account before Level 3/4 sanctions finalized; parents promptly notified.  
  Roles: Students, parents/guardians, school administration. Conditions/exceptions: Explicitly Level 3 or Level 4 sanctions.. Related: Not specified.
- **3.2 Appeals Window (PDF p.5)** — Formal suspension/expulsion appeal due within five business days to Principal's Office.  
  Roles: Students, parents/guardians, Principal's Office. Conditions/exceptions: Applies to formal suspension or expulsion decisions.. Related: Not specified.

## RIS-WS-2026 — Student Welfare and Safeguarding Policy

**Scope:** Child protection, immediate reporting, clinic/medications/allergies, counseling/IEPs and safer recruitment  
**Policy owner:** Designated Safeguarding Lead (DSL)  
**Cross-references:** RIS-TSH-2026; RIS-HS-2026; RIS-IT-2026; RIS-PCE-2026

- **1.1 Paramount Priority (PDF p.3)** — Annual training for employees and volunteers on recognizing abuse, neglect and online exploitation.  
  Roles: Employees, volunteers, safeguarding leadership. Conditions/exceptions: Annual training.. Related: RIS-TSH-2026, RIS-PCE-2026
- **2.1 Immediate Reporting Duty (PDF p.4)** — Staff must immediately report suspected/disclosed child abuse or self-harm to DSL using specified contact/Form; never promise secrecy.  
  Roles: Staff, DSL. Conditions/exceptions: Immediate reporting; includes suspicion or disclosure of abuse/self-harm.. Related: RIS-HS-2026
- **3.1 Prescription Storage (PDF p.5)** — Prescription medication locked in clinic with written parent and physician orders; EpiPens/inhalers require individualized Action Plan.  
  Roles: Students, parents/guardians, School Nurse. Conditions/exceptions: Emergency EpiPens/inhalers require individualized Action Plan.. Related: RIS-SH-2026
- **4.1 Mental Health & IEP Services (PDF p.6)** — Counseling access routes and annual IEP review are specified.  
  Roles: Students, parents/guardians, teachers, School Counselor. Conditions/exceptions: Counseling confidential; IEPs for documented learning differences; reviewed annually.. Related: RIS-EX-2026
- **5.1 Vetting Standards (PDF p.7)** — Pre-engagement vetting requirements apply to employees, bus drivers and regular volunteers.  
  Roles: Employees, bus drivers, regular volunteers, HR/safeguarding leadership. Conditions/exceptions: Before working with students; regular volunteers.. Related: RIS-PCE-2026, RIS-TR-2026

## RIS-TSH-2026 — Teacher and Staff Handbook

**Scope:** Staff contacts, working hours, duties, grading deadlines, leave, payroll, PD funding and resignation notice  
**Policy owner:** Human Resources Office & Principal's Office  
**Cross-references:** RIS-WS-2026; RIS-EX-2026; RIS-DP-2026; RIS-ATT-2026

- **1.1 Equal Opportunity Employer — Contacts (PDF p.3)** — Lists key school contacts and extensions.  
  Roles: Faculty, administrative staff, support personnel. Conditions/exceptions: Contacts as listed in policy.. Related: Not specified.
- **2.1 Faculty Hours (PDF p.4)** — Defines full-time teaching staff hours, biometric check-in and weekly meeting.  
  Roles: Full-time teaching staff. Conditions/exceptions: Meeting is Wednesday 2:45–3:45 PM; 15 minutes extend beyond stated 3:30 PM end.. Related: Not specified.
- **3.1 Lesson Plans & SIS Deadlines (PDF p.5)** — Lesson plan and grade-entry deadlines are specified.  
  Roles: Teachers, Department Heads. Conditions/exceptions: Weekly Friday 4:00 PM; formative 5 school days; mid-term/final 7 school days.. Related: RIS-EX-2026
- **4.1 Annual Leave Categories (PDF p.6)** — Defines paid leave allowances and notification/documentation conditions for full-time employees.  
  Roles: Full-time employees, HR, Principal. Conditions/exceptions: Mid-year hires pro-rated; maternity/paternity per statutory and contract terms.. Related: Not specified.
- **5.1 Payroll & PD Stipend (PDF p.7)** — Payroll date and maximum annual PD funding stated.  
  Roles: Employees, teachers, HR/Finance. Conditions/exceptions: PD funding requires approval; up to $1,000/year.. Related: Not specified.
- **5.2 Resignation Notice (PDF p.7)** — Different resignation notice periods by staff category.  
  Roles: Teaching staff, administrative/support staff, HR. Conditions/exceptions: Written notice; calendar days.. Related: Not specified.

## RIS-ADM-2026 — Admissions and Enrollment Policy

**Scope:** Age placement, application windows/packet, priority tiers, offer acceptance, deposit and withdrawal  
**Policy owner:** Office of Admissions & Registrar  
**Cross-references:** RIS-AR-2026; RIS-FP-2026; RIS-WS-2026

- **1.1 Non-Discrimination (PDF p.3)** — Admissions non-discrimination grounds and age-based placement reference date stated.  
  Roles: Prospective applicants, families, Admissions Office. Conditions/exceptions: Example: Grade 1 = 6 years old; precise age-cutoff boundary rules beyond example not specified.. Related: Not specified.
- **2.1 Key Deadlines (PDF p.4)** — Lists application windows, required documents and application fee.  
  Roles: Prospective applicants, parents/guardians, Registrar. Conditions/exceptions: Teacher recommendation applies Grades 6–12; application fee non-refundable.. Related: Not specified.
- **3.1 Priority Tiers (PDF p.5)** — Defines oversubscription priority order.  
  Roles: Applicants, Admissions Office, Registrar. Conditions/exceptions: Applies when grades are oversubscribed; within Tier 4, completion date matters.. Related: Not specified.
- **4.1 Seat Deposit & Withdrawal (PDF p.6)** — Offer acceptance deadline, deposit and withdrawal notice procedure stated.  
  Roles: Accepted families, Registrar. Conditions/exceptions: 10 business days to confirm; $500 deposit non-refundable but credited to Term 1; withdrawal 30 calendar days prior.. Related: RIS-FP-2026

## RIS-FP-2026 — School Fees and Payment Policy

**Scope:** Tuition/fees, payment schedules, late penalties/holds, sibling discounts, scholarships and refunds  
**Policy owner:** Office of Finance & Business Operations (CFO)  
**Cross-references:** RIS-ADM-2026; RIS-AR-2026; RIS-SH-2026

- **1.1 Base Tuition (USD) (PDF p.3)** — Lists annual tuition and tech/lab fee by division/grade band.  
  Roles: Families, Finance Office, Registrar. Conditions/exceptions: Amounts are USD; tuition and tech/lab fee are separate columns.. Related: RIS-ADM-2026
- **2.1 Schedules (PDF p.4)** — Payment schedule options and annual-plan discount are specified.  
  Roles: Families, Finance Office. Conditions/exceptions: Annual plan 3% discount condition; quarterly plan $100 admin fee.. Related: Not specified.
- **2.2 Grace Period & Financial Holds (PDF p.4)** — Grace period, alternative late-fee expressions and financial-hold trigger/consequences specified.  
  Roles: Families, Finance Office, Registrar. Conditions/exceptions: 30+ days overdue; fee wording uses 'or' without selection method.. Related: Not specified.
- **3.1 Sibling Discounts (PDF p.5)** — Sibling discounts and merit scholarship range/eligibility stated.  
  Roles: Families, students Grades 9–12, Finance Office. Conditions/exceptions: Discount on base tuition; scholarship GPA 3.50 and qualifying students.. Related: Not specified.
- **3.2 Withdrawal Refunds (PDF p.5)** — Refund percentages depend on withdrawal timing.  
  Roles: Families, Finance Office, Registrar. Conditions/exceptions: Before July 1 less $500 deposit; subsequent periods as stated; deposit interaction needs clarification.. Related: RIS-ADM-2026

## RIS-IT-2026 — IT and Acceptable Use Policy

**Scope:** Managed devices, network filtering, passwords/MFA, assignment AI tiers, privacy and incident reporting  
**Policy owner:** Office of IT & CISO  
**Cross-references:** RIS-CC-2026; RIS-EX-2026; RIS-DP-2026; RIS-TSH-2026

- **1.1 1:1 Program (Grades 6–12) (PDF p.3)** — Managed device provision and damage/loss charges stated.  
  Roles: Students, parents/guardians, IT Office. Conditions/exceptions: Grades 6–12; second or subsequent accidental repair charged full actual cost.. Related: Not specified.
- **2.1 Security Controls (PDF p.4)** — Network filtering, prohibited bypass, password minimum and staff MFA requirements stated.  
  Roles: Students, staff, IT Office. Conditions/exceptions: MFA requirement expressly applies to staff @ris.edu and SIS accounts.. Related: RIS-DP-2026
- **3.1 Transparent AI Use (PDF p.5)** — Three assignment AI-use tiers and disclosure/citation requirements stated.  
  Roles: Students, teachers. Conditions/exceptions: Assignment tier determines permitted use; unauthorized Tier 1 use is Level 3 offense.. Related: RIS-EX-2026, RIS-DP-2026
- **4.1 Reporting Lost Devices (PDF p.6)** — Incident reporting contact and 24-hour deadline; prohibited digital conduct.  
  Roles: Students, staff, IT Helpdesk. Conditions/exceptions: Lost, stolen or compromised devices; within 24 hours.. Related: RIS-CC-2026, RIS-WS-2026

## RIS-TR-2026 — School Transport and Bus Safety Policy

**Scope:** Bus zones/fees, Grade 1–5 release, conduct/sanctions, fleet safety and weather delay communications  
**Policy owner:** Transport & Campus Operations Office  
**Cross-references:** RIS-CC-2026; RIS-DP-2026; RIS-FP-2026; RIS-ATT-2026

- **1.1 Annual Bus Fees (PDF p.3)** — Bus registration deadline, zone fees and refund timing stated.  
  Roles: Parents/guardians, Transport Office, Finance Office. Conditions/exceptions: Optional registration; Zone A within 5 miles; Zone B 5–12 miles.. Related: RIS-FP-2026
- **2.1 Grade 1–5 Release Rule (PDF p.4)** — Grade 1–5 students released only to SIS-listed authorized adults; otherwise return to Main Office.  
  Roles: Students Grades 1–5, parents/guardians, bus drivers/monitors, Main Office. Conditions/exceptions: Applies elementary Grades 1–5; no adult present at stop.. Related: Not specified.
- **3.1 Safety Rules (PDF p.5)** — Bus conduct requirements and possible sanction range stated.  
  Roles: Bus riders, parents/guardians, drivers/monitors, school administration. Conditions/exceptions: Sanctions escalate; specific infraction-to-sanction mapping not specified.. Related: RIS-CC-2026, RIS-DP-2026
- **4.1 GPS, CCTV & Weather (PDF p.6)** — Fleet safety features and weather cancellation communication deadline stated.  
  Roles: Transport Office, drivers/monitors, parents/guardians, bus riders. Conditions/exceptions: Weather cancellation via SMS/email by 5:45 AM.. Related: RIS-HS-2026

## RIS-HS-2026 — Health Safety and Emergency Policy

**Scope:** Visitor access, emergency alert codes, evacuation, AED/EMS and family reunification  
**Policy owner:** Campus Safety & Facilities Office  
**Cross-references:** RIS-WS-2026; RIS-TSH-2026; RIS-TR-2026; RIS-CC-2026

- **1.1 Controlled Entry (PDF p.3)** — Gate control and visitor entry requirements stated.  
  Roles: Visitors, Main Gate/security staff, school staff. Conditions/exceptions: During instructional hours; visitor requirements throughout visit.. Related: RIS-TSH-2026
- **2.1 Plain-Language Alert Codes (PDF p.4)** — Four alert codes map to scenarios and actions.  
  Roles: Students, faculty, staff, visitors, safety staff. Conditions/exceptions: Actions differ by code; North Field Assembly Point for EVACUATE.. Related: Not specified.
- **3.1 Medical Emergencies (PDF p.5)** — AED locations and EMS escalation rule stated.  
  Roles: Staff, students, Campus Safety, Health Clinic. Conditions/exceptions: Life-threatening emergencies; no waiting for parent permission.. Related: RIS-WS-2026
- **4.1 Controlled Release (PDF p.6)** — Crisis communication interval and controlled student release location/ID requirement stated.  
  Roles: Parents/guardians, students, school leadership, safety staff. Conditions/exceptions: Post-crisis release at specified reunification zone; valid photo ID.. Related: RIS-WS-2026, RIS-TR-2026

## RIS-PCE-2026 — Parent and Community Engagement Policy

**Scope:** Parent communication/conferences, volunteering/vetting, privacy/photography and complaint ladder  
**Policy owner:** Office of Communications & Community Relations  
**Cross-references:** RIS-SH-2026; RIS-TSH-2026; RIS-WS-2026; RIS-HS-2026

- **1.1 Response Times (PDF p.3)** — Routine parent email response target and conference months stated.  
  Roles: Parents/guardians, staff. Conditions/exceptions: Excludes weekends/holidays; phrase 'one business day (24 hours)' may need clarification.. Related: Not specified.
- **2.1 Volunteer Requirements (PDF p.4)** — Volunteer registration, briefing, ID check-in and role-based background check requirement stated.  
  Roles: Volunteers, parents/guardians, Main Gate staff, safeguarding staff. Conditions/exceptions: Background checks explicitly apply to overnight or unsupervised roles.. Related: RIS-WS-2026, RIS-HS-2026
- **3.1 Photography & Social Media (PDF p.5)** — Parent photography and posting restrictions stated.  
  Roles: Parents/guardians, event staff. Conditions/exceptions: Other students may not be posted online without explicit parental consent.. Related: RIS-WS-2026
- **4.1 Constructive Escalation (PDF p.6)** — Four-step complaint ladder and target response times stated.  
  Roles: Parents/guardians, teachers/coaches, Department Heads, Vice Principals, Principal's Office. Conditions/exceptions: Step 1 is acknowledgment; Step 4 written decision; intermediate target response wording is not further defined.. Related: Not specified.