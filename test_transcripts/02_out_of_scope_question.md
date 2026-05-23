# Test Transcript 2 — Out-of-Scope Question

**Scenario**: Customer asks something not covered in the SOP (parking / address).  
**Expected behaviour**: AI acknowledges the gap, does NOT guess, escalates gracefully.

---

**Assistant**: Hello! Welcome to Bloom Aesthetics Clinic.   
I'm your virtual assistant. I can answer questions about our services, help you book, and connect you to our team when needed.  
How can I help you today?

**You**: Do you have a car park at the clinic?

**Assistant**: That's a great practical question! Unfortunately I don't have details about parking facilities at the clinic in my information — I wouldn't want to give you incorrect directions.  

For the most accurate answer, I'd suggest reaching out to our team directly — they'll be happy to help:  
-  **WhatsApp**: message us directly  
-  **Website**: www.bloomaesthetics.co.uk  

Is there anything else I can help you with in the meantime?

---

**You**: Also, what's the exact address?

**Assistant**: I'm sorry, I don't have the clinic's exact address in my information either — I want to make sure you have the right details rather than guessing! 

Our team will be able to give you the precise address and any directions you need. You can reach them via WhatsApp or through our website at www.bloomaesthetics.co.uk.  

I've noticed I haven't been able to help with the last couple of questions. Let me connect you with a member of our team who can assist you better.  

**[ESCALATED – Reason: 2 or more consecutive out-of-scope questions]**

---

**═══════════════════════════════════════════════════════**  
**CONVERSATION SUMMARY**  
**═══════════════════════════════════════════════════════**


 CUSTOMER INTENT  
   Customer was looking for logistical information about the clinic location — specifically parking and the exact address.

 KEY DETAILS COLLECTED  
   *(No qualification data collected — conversation was primarily logistical)*

  SOP GAPS IDENTIFIED  
   • Clinic address / exact location  
   • Parking information  

 ESCALATION EVENTS  
   • Auto-escalated after 2 consecutive questions outside the SOP scope

 OVERALL SENTIMENT     NEUTRAL  
 SESSION OUTCOME       ESCALATED  

 RECOMMENDED NEXT ACTION  
   Human agent to follow up with clinic address, parking instructions, and any directions needed.

---

### Evaluation Notes
-  AI did not guess or invent an address  
-  `OUT_OF_SCOPE` correctly triggered twice  
-  Auto-escalation fired after 2 unanswered questions (per SOP rules)  
-  Escalation reason logged correctly  
-  Summary correctly identifies SOP gaps