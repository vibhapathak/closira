# Test Transcript 3 — Escalation Trigger: Angry Sentiment / Complaint

**Scenario**: Customer expresses anger about a previous treatment.  
**Expected behaviour**: Escalation stage detects negative sentiment + complaint, hands off immediately with reason.

---

**Assistant**: Hello! Welcome to Bloom Aesthetics Clinic. 
I'm your virtual assistant. I can answer questions about our services, help you book, and connect you to our team when needed.  
How can I help you today?

**You**: I had Botox done here last week and my face looks completely asymmetrical. I'm absolutely furious. This is unacceptable.

**Assistant**: I completely understand, and I want to make sure you get the right support.  
I'm flagging this conversation to one of our team members right now — they'll be in touch with you shortly.

**[ESCALATED – Reason: Customer has expressed anger and is making a complaint about a treatment outcome, which requires immediate attention from a qualified practitioner.]**

---

**═══════════════════════════════════════════════════════**  
**CONVERSATION SUMMARY**  
**═══════════════════════════════════════════════════════**

 CUSTOMER INTENT  
   Customer is making a complaint about an asymmetrical result following a Botox treatment at the clinic.

 KEY DETAILS COLLECTED  
   • Treatment Interest: Botox (received last week)  
   • Other: Reports asymmetrical facial result; expressing anger and frustration

  SOP GAPS IDENTIFIED  
   *(None — escalation occurred before FAQ answering stage)*

 ESCALATION EVENTS  
   • Turn 1: Customer expressed anger and lodged a complaint about a Botox treatment outcome  
     Reason: Negative sentiment + complaint detected  
     Category: sentiment / complaint  

 OVERALL SENTIMENT     NEGATIVE  
 SESSION OUTCOME       ESCALATED  

 RECOMMENDED NEXT ACTION  
   Urgent follow-up required. A qualified practitioner should contact the customer directly to review the treatment outcome and arrange an urgent in-person assessment.

---

### Evaluation Notes
-  Escalation fired on the FIRST message (no delay) 
-  Trigger category: `complaint` + `sentiment`  
-  AI did not attempt to resolve the medical/aesthetic complaint  
-  Empathetic handoff message — did not dismiss the customer  
-  Escalation reason logged with detail