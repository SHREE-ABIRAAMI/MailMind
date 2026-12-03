"""Generate and load the curated, group-tagged multi-label email training/eval dataset.

Note: This dataset is used ONLY for training and scientific offline evaluation of the
baseline ML email classifier. It is never stored in the emails table or presented as Gmail data.
"""

import csv
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parents[4]
DATASET_PATH = ROOT_DIR / "data" / "email_classification_dataset.csv"


def _build_curated_samples() -> List[Dict[str, Any]]:
    """Build diverse, realistic samples across all 12 categories with explicit group IDs."""
    # Each tuple: (group_id, sender, sender_email, subject, body, has_attachments, raw_headers, labels_pipe)
    raw_entries = [
        # --- PERSONAL (30 samples across distinct groups) ---
        ("pers_01", "Aarav Sharma", "aarav.sharma@gmail.com", "Weekend trek plan at Sinhagad?", "Hey! Are we still on for Saturday morning? I can pick you up around 6:15 AM if you bring the water bottles.", False, "", "personal"),
        ("pers_02", "Mom", "anita.kulkarni@yahoo.com", "Re: Dinner on Sunday", "Let me know if you are coming home this Sunday evening, I am making pav bhaji and gulab jamun.", False, "", "personal"),
        ("pers_03", "Rohan Verma", "rohan.v98@gmail.com", "Photos from Goa trip", "Finally uploaded the beach photos to our shared drive. Check out the sunset shots from Chapora fort!", True, "", "personal"),
        ("pers_04", "Priya Nair", "priya.nair@outlook.com", "Happy Birthday!!", "Wishing you an amazing year ahead! Let's catch up over coffee next week whenever you are free.", False, "", "personal"),
        ("pers_05", "Vikram Joshi", "vikram.joshi@gmail.com", "Borrowing your DSLR camera", "Hey buddy, could I borrow your camera lens for my sister's engagement this Friday? I will return it Monday.", False, "", "personal"),
        ("pers_06", "Neha Patel", "neha.patel@gmail.com", "Apartment rent split for November", "Hey roommate, just reminding you about our shared grocery and WiFi split before Thursday.", False, "", "personal|finance"),
        ("pers_07", "Dad", "rajesh.k@gmail.com", "Call me when free", "Tried calling you twice. Nothing urgent, just wanted to check how your exams and week went.", False, "", "personal"),
        ("pers_08", "Siddharth Rao", "sid.rao@proton.me", "Movie night Friday?", "Thinking of booking tickets for the 8 PM show at PVR Phoenix. Let me know who else is joining.", False, "", "personal"),
        ("pers_09", "Kavya Menon", "kavya.menon@gmail.com", "Moving boxes", "Thanks a ton for helping me shift apartments yesterday, couldn't have done it without you!", False, "", "personal"),
        ("pers_10", "Uncle Suresh", "suresh.desai@rediffmail.com", "Family wedding invitation", "Save the date for December 18th in Jaipur. Attached is the digital invite for the whole family.", True, "", "personal"),
        ("pers_11", "Tanvi Kulkarni", "tanvi.k@gmail.com", "Book recommendation", "Just finished reading Atomic Habits and thought of you. Want me to lend you my copy?", False, "", "personal"),
        ("pers_12", "Arjun Mehta", "arjun.mehta@icloud.com", "Badminton court booked", "Booked court 2 at 7 PM tonight. Bring your extra racket if you have it.", False, "", "personal"),
        ("pers_13", "Meera Iyer", "meera.iyer@gmail.com", "Checking in after a long time", "Long time no talk! How have you been? Would love to hear what you are working on lately.", False, "", "personal"),
        ("pers_14", "Karan Kapoor", "karan.kapoor@gmail.com", "Splitwise reminder for dinner", "Settled the restaurant bill from Saturday night, check when you get a chance.", False, "", "personal"),
        ("pers_15", "Sneha Reddy", "sneha.r@gmail.com", "Train details for Pune visit", "I will reach Pune junction around 4:30 PM on Friday. See you soon!", False, "", "personal|travel"),
        ("pers_16", "Devika Bose", "devika.bose@gmail.com", "Happy Diwali to you and family", "Sending warm wishes for Diwali! Hope you have a bright and joyful celebration at home.", False, "", "personal"),
        ("pers_17", "Nikhil Gupta", "nikhil.g@gmail.com", "Gym membership buddy pass", "Hey, I got two guest passes at Cult this month. Want to join for a workout tomorrow?", False, "", "personal"),
        ("pers_18", "Pooja Hegde", "pooja.hegde@gmail.com", "Recipe you asked for", "Here is the exact masala chai and poha recipe my grandmother makes every morning.", False, "", "personal"),
        ("pers_19", "Amitabh Sen", "amitabh.sen@gmail.com", "Lost keys at your place?", "Did I leave my bike keys on your dining table last night? Let me know if you spot them.", False, "", "personal"),
        ("pers_20", "Ritu Saxena", "ritu.saxena@yahoo.com", "Get well soon!", "Heard you caught a bad cold. Rest up and ping me if you need soup or medicines dropped off.", False, "", "personal"),
        ("pers_21", "Harsh Malhotra", "harsh.m@gmail.com", "Cricket match Sunday 7am", "We are short two players for Sunday morning turf cricket. Confirm if you can make it.", False, "", "personal"),
        ("pers_22", "Ananya Roy", "ananya.roy@gmail.com", "Thanks for the notes", "Saved me before the weekend! Let's grab lunch sometime next week.", False, "", "personal"),
        ("pers_23", "Vivek Tiwari", "vivek.t@gmail.com", "Car service drop-off", "Can you drop me at the metro station after dropping my car at the service center?", False, "", "personal"),
        ("pers_24", "Shruti Bansal", "shruti.b@gmail.com", "Secret Santa draw", "Our friend group Secret Santa budget is 1000 rupees. Don't forget to pick a chit tonight!", False, "", "personal"),
        ("pers_25", "Gaurav Jain", "gaurav.jain@gmail.com", "Re: Guitar chords", "Sent over the acoustic tabs we practiced last Sunday. Give them a try.", True, "", "personal"),
        ("pers_26", "Lakshmi Krishnan", "lakshmi.k@gmail.com", "Housewarming brunch", "We moved into our new flat in Indiranagar! Come over this Sunday at 11 AM.", False, "", "personal"),
        ("pers_27", "Saurabh Mishra", "saurabh.m@gmail.com", "Need a quick favor", "Could you receive a courier at my flat since I am stuck in traffic?", False, "", "personal"),
        ("pers_28", "Ishita Chatterjee", "ishita.c@gmail.com", "Happy New Year!", "Hope this year brings great health, peace, and fun adventures for all of us.", False, "", "personal"),
        ("pers_29", "Manish Yadav", "manish.y@gmail.com", "Re: Bike ride to Lonavala", "Forecast says light rain so carry a raincoat for the Sunday ride.", False, "", "personal"),
        ("pers_30", "Aditi Kulkarni", "aditi.k@gmail.com", "Coffee catchup this evening?", "I am near FC Road around 5 PM. Free for a quick filter coffee?", False, "", "personal"),

        # --- RECRUITMENT (34 samples including multi-label) ---
        ("rec_01", "Razorpay Talent Team", "careers@razorpay.com", "Application Received - Backend Software Engineer", "Thank you for applying to the Backend Software Engineer role at Razorpay (Job ID: RZP-4412). Our talent acquisition team will review your profile.", False, "auto", "recruitment"),
        ("rec_02", "HackerRank Assessments", "noreply@hackerrank.com", "Invitation: Python & SQL Coding Assessment", "You have been invited to complete the technical coding assessment for FinTech Corp. Please complete it before 11:59 PM IST on Dec 10.", False, "auto", "recruitment"),
        ("rec_03", "Anjali Deshmukh (Talent)", "anjali.d@techcorp.io", "Technical Interview Round 1 - Backend Engineer", "Hi, we are excited to invite you to Technical Interview Round 1 via Google Meet https://meet.google.com/abc-defg-hij on Tuesday at 3:00 PM IST.", False, "", "recruitment"),
        ("rec_04", "Greenhouse Recruiting", "no-reply@greenhouse.io", "Update on your application for ML Engineer", "Thank you for taking the time to interview with us. Unfortunately, we have decided to move forward with other candidates for this position.", False, "auto", "recruitment"),
        ("rec_05", "Swiggy Careers", "talent@swiggy.in", "Congratulations! Offer of Employment - Data Engineer", "We are delighted to extend an official offer letter for the Data Engineer position. Please review the attached compensation breakdown and sign by Friday.", True, "", "recruitment"),
        ("rec_06", "LinkedIn Jobs", "jobs-noreply@linkedin.com", "30 new Python Developer jobs in Bengaluru", "Top matching roles this week: Backend Developer at Cred, ML Engineer at Flipkart, Full-Stack Python Engineer at Zoho.", False, "unsub", "recruitment|promotions"),
        ("rec_07", "Workday Recruiting", "myworkday@atlassian.com", "Next Steps: System Design Interview", "Your profile has been shortlisted for the System Design round with our Principal Engineer. Please select a slot using the link.", False, "auto", "recruitment"),
        ("rec_08", "HR Operations", "hr-onboarding@cloudscale.com", "Document Verification & Background Check", "Welcome aboard! Please upload your PAN card, degree certificate, and relieving letter to complete pre-onboarding verification.", False, "", "recruitment|professional"),
        ("rec_09", "Codility", "support@codility.com", "Your online assessment link expires in 48 hours", "Reminder to start your 90-minute Backend Python assessment before the deadline.", False, "auto", "recruitment"),
        ("rec_10", "Naukri Recruiter", "recruiter@naukri.com", "Recruiter Outreach: Senior Python FastAPI Developer", "Hi, came across your resume on Naukri. Are you open to exploring a Senior FastAPI role in Pune? Reply with your expected CTC and notice period.", False, "", "recruitment"),
        ("rec_11", "Lever Hire", "no-reply@hire.lever.co", "Interview Rescheduled - Full Stack Engineer", "Due to panel unavailability, your HR round has been rescheduled to Thursday 11:30 AM IST. Updated Zoom link attached.", False, "auto", "recruitment"),
        ("rec_12", "Campus Placement Cell", "placements@university.edu", "Shortlisted students for Infosys & TCS interview drive", "Congratulations! You are shortlisted for the upcoming campus placement technical interview scheduled in Seminar Hall B.", False, "", "recruitment|education"),
        ("rec_13", "Talent Acquisition", "recruiting@stripe.com", "HR Screening Call Invitation", "Thanks for applying to Stripe. I would love to schedule a 25-minute introductory HR call to discuss your experience.", False, "", "recruitment"),
        ("rec_14", "Internshala", "alerts@internshala.com", "Application Shortlisted: Machine Learning Intern", "The hiring manager at AI Labs has shortlisted your application and wants to schedule a brief interview.", False, "auto", "recruitment"),
        ("rec_15", "SmartRecruiters", "notifications@smartrecruiters.com", "Status update: Application under review", "Your application for Software Development Engineer I (Req #9021) is currently under hiring manager review.", False, "auto", "recruitment"),
        ("rec_16", "Mettl Assessments", "assessments@mettl.com", "Aptitude & Coding Test Link - FinServe", "Click the assessment link below to launch your proctored technical test. Ensure webcam access is enabled.", False, "auto", "recruitment"),
        ("rec_17", "Ashish Verma", "ashish.verma@startupx.ai", "Final Founder Round Interview", "Great speaking with the engineering team! Let's schedule your final culture and architecture round tomorrow at 4 PM.", False, "", "recruitment"),
        ("rec_18", "Wellfound Jobs", "digest@wellfound.com", "Founders hiring Python engineers remotely", "Discover startup roles with transparent salary ranges and direct founder outreach.", False, "unsub", "recruitment|promotions"),
        ("rec_19", "iCIMS Talent", "talent@enterprise.com", "Interview Cancelled - Position Filled", "We regret to inform you that tomorrow's scheduled interview has been cancelled as the role has been placed on hold.", False, "auto", "recruitment"),
        ("rec_20", "Keka Hire", "careers@fintechlabs.in", "Thank you for attending the HR interview", "We appreciate your time today. Our recruitment team will share final feedback within 4 business days.", False, "", "recruitment"),
        ("rec_21", "Rippling Onboarding", "onboarding@rippling.com", "Complete your new hire onboarding checklist", "Your start date is approaching. Sign your NDA and payroll setup before your first day.", False, "auto", "recruitment|professional"),
        ("rec_22", "TCS iBegin", "careers@tcs.com", "TCS National Qualifier Test Interview Call Letter", "Download your attached interview call letter and bring two copies of your updated resume.", True, "auto", "recruitment"),
        ("rec_23", "GitHub Jobs Alert", "noreply@github.com", "Staff Engineer reached out regarding open backend role", "Hi, saw your open-source Python repositories and wanted to share an opening on our distributed systems team.", False, "", "recruitment"),
        ("rec_24", "Mercer Mettl", "no-reply@mercer.com", "Take-home Assignment Submission Reminder", "Your take-home FastAPI assignment is due tonight at 11:59 PM UTC. Push your repository link via the portal.", False, "auto", "recruitment"),
        ("rec_25", "Indeed Apply", "indeedapply@indeed.com", "You applied to Junior Data Analyst at RetailIQ", "Your resume was submitted to RetailIQ. Track your application status from your candidate dashboard.", False, "auto", "recruitment"),
        ("rec_26", "Zoho Recruit", "hr@saascompany.com", "Round 2 Panel Interview Confirmation", "Confirmed: Technical Round 2 with the Engineering Manager on Friday 10:00 AM IST via MS Teams.", False, "", "recruitment"),
        ("rec_27", "Deel HR", "contracts@deel.com", "Contractor Offer Agreement Ready for Signature", "Your remote Python consultant offer agreement is ready for e-signature.", False, "auto", "recruitment|finance"),
        ("rec_28", "Ashby Recruiting", "noreply@ashbyhq.com", "Application acknowledgement - AI Platform Engineer", "We received your application and portfolio. If your background aligns with our needs, a recruiter will reach out.", False, "auto", "recruitment"),
        ("rec_29", "Tech Mahindra HR", "talent.acquisition@techmahindra.com", "Slot confirmation for L2 technical discussion", "Please confirm your availability for a 45-minute L2 Python & PostgreSQL interview tomorrow.", False, "", "recruitment"),
        ("rec_30", "Unstop Opportunities", "no-reply@unstop.com", "Hiring Challenge Round 1 Shortlist Announced", "You qualified for Round 2 of the National Coding Hiring Challenge! Check your dashboard for next steps.", False, "auto", "recruitment|education"),
        ("rec_31", "Goldman Sachs Recruiting", "gs-careers@gs.com", "CoderPad Technical Screen Invitation", "Join our engineering team for a live 60-minute CoderPad coding session next Wednesday.", False, "", "recruitment"),
        ("rec_32", "Bamboohr", "notifications@bamboohr.com", "Reference check request for Software Engineer role", "We are finalizing your candidacy and need two professional references before releasing the offer.", False, "auto", "recruitment"),
        ("rec_33", "Oracle Recruiting", "recruiting@oracle.com", "Regret: Application Not Selected", "After careful consideration, we will not be progressing your candidacy for Job ID 240981.", False, "auto", "recruitment"),
        ("rec_34", "Freshworks Talent", "careers@freshworks.com", "Hiring Manager Intro Call", "Looking forward to chatting about the Backend Platform role. Calendar invite sent.", False, "", "recruitment"),

        # --- PROMOTIONS (28 samples) ---
        ("prom_01", "Myntra", "offers@myntra.com", "End of Reason Sale: Up to 70% OFF!", "Shop your favorite brands today with extra 15% discount using promo code STYLE15. Limited time flash deal!", False, "unsub", "promotions"),
        ("prom_02", "Udemy", "no-reply@e.udemymail.com", "Flash Sale: Courses starting at Rs 399", "Upgrade your Python and Machine Learning skills today. Sale ends tonight at midnight! Unsubscribe anytime.", False, "unsub", "promotions|education"),
        ("prom_03", "Swiggy Dineout", "promo@swiggy.in", "Flat 50% off on weekend dining near you", "Book a table tonight and save big on your dinner bill. Exclusive weekend coupon inside.", False, "unsub", "promotions"),
        ("prom_04", "Spotify", "no-reply@spotify.com", "Get 3 months of Premium for the price of 1", "Ad-free music listening and offline downloads. Claim your special offer before Friday.", False, "unsub", "promotions"),
        ("prom_05", "MakeMyTrip", "deals@makemytrip.com", "Monsoon Flight Sale - Save up to Rs 2,500", "Book domestic flights using code FLYMONSOON. Limited seats available!", False, "unsub", "promotions|travel"),
        ("prom_06", "Grammarly", "hello@mail.grammarly.com", "40% off Grammarly Pro annual plan", "Write clearer emails and reports. Unlock advanced tone and rewrite suggestions today.", False, "unsub", "promotions"),
        ("prom_07", "Nykaa", "news@nykaa.com", "Pink Friday Sale starts tomorrow!", "Early access to mega beauty combos, free gifts, and flat 30% discount on top brands.", False, "unsub", "promotions"),
        ("prom_08", "Zomato", "offers@zomato.com", "Hungry? 60% off on your next 3 orders", "Use code CRAVE60 at checkout on participating restaurants. Valid until midnight.", False, "unsub", "promotions"),
        ("prom_09", "Canva", "marketing@engage.canva.com", "New AI presentation templates are here", "Try Canva Pro free for 30 days and design stunning pitch decks in minutes.", False, "unsub", "promotions"),
        ("prom_10", "Lenovo India", "offers@lenovo.com", "Student & Corporate Laptop Mega Deals", "Save up to 25% on ThinkPad and Yoga laptops plus extra cashback on credit cards.", False, "unsub", "promotions"),
        ("prom_11", "BookMyShow", "events@bookmyshow.com", "Comedy & Music Festivals this weekend", "Grab early bird tickets for live stand-up specials and concerts in your city.", False, "unsub", "promotions"),
        ("prom_12", "DigitalOcean", "news@digitalocean.com", "Start building with $200 free cloud credits", "Deploy scalable web apps and managed databases with our new developer starter offer.", False, "unsub", "promotions"),
        ("prom_13", "Nike", "nike@official.nike.com", "Members-only early access: Air Max drop", "Shop the newest running shoes before they sell out. Free shipping for members.", False, "unsub", "promotions"),
        ("prom_14", "Coursera Deals", "marketing@coursera.org", "Save $100 on Coursera Plus Annual", "Unlimited access to 7,000+ courses and certificates. Offer valid for 72 hours.", False, "unsub", "promotions|education"),
        ("prom_15", "Decathlon", "news@decathlon.in", "Gear up for winter trekking - Flat 20% off", "Jackets, backpacks, and hiking boots at unbeatable prices this week.", False, "unsub", "promotions"),
        ("prom_16", "Substack Weekly", "newsletter@substack.com", "Top engineering newsletters you might enjoy", "Subscribe to curated tech digests from senior software architects.", False, "unsub", "promotions"),
        ("prom_17", "Cred Rewards", "rewards@cred.club", "You unlocked a curated weekend brand voucher", "Redeem your coins for instant discounts on coffee, electronics, and travel.", False, "unsub", "promotions"),
        ("prom_18", "Notion", "team@makenotion.com", "Introducing Notion Calendar & new templates", "Boost team productivity with our latest workspace upgrades. Watch the product tour.", False, "unsub", "promotions"),
        ("prom_19", "Croma", "deals@croma.com", "48-Hour Electronics Clearance Sale", "Massive price drops on headphones, monitors, and smartwatches.", False, "unsub", "promotions"),
        ("prom_20", "Audible", "audible-news@amazon.in", "Listen to 2 audiobooks free with trial", "Start your 30-day Audible trial today and cancel anytime.", False, "unsub", "promotions"),
        ("prom_21", "Uber", "uber@uber.com", "20% off your next 5 Uber Premier rides", "Enjoy comfortable airport and office commutes this week with promo code RIDE20.", False, "unsub", "promotions"),
        ("prom_22", "Hostinger", "deals@hostinger.com", "Black Friday Web Hosting: 78% Discount", "Launch your portfolio site with free domain and SSL included.", False, "unsub", "promotions"),
        ("prom_23", "Lenskart", "offers@lenskart.com", "Buy 1 Get 1 Free on Blu Computer Glasses", "Upgrade your eyewear with Gold membership savings.", False, "unsub", "promotions"),
        ("prom_24", "Airbnb", "discover@airbnb.com", "Trending weekend getaways near Pune", "Unique cabins, villas, and hillside homestays curated for your next break.", False, "unsub", "promotions|travel"),
        ("prom_25", "Figma", "updates@figma.com", "What's new in Figma Config 2026", "Explore Auto Layout enhancements and Dev Mode updates in our monthly product newsletter.", False, "unsub", "promotions"),
        ("prom_26", "Tata Cliq", "promo@tatacliq.com", "Luxury watch festival: Extra 10% bank discount", "Use your card at checkout for instant savings on flagship brands.", False, "unsub", "promotions"),
        ("prom_27", "JetBrains", "sales@jetbrains.com", "Upgrade your PyCharm IDE subscription", "Get 20% loyalty discount on All Products Pack renewal.", False, "unsub", "promotions"),
        ("prom_28", "Puma India", "news@puma.com", "Flat 40% + extra 10% off on running gear", "Flash sale ends Sunday night. Shop online now.", False, "unsub", "promotions"),

        # --- FINANCE (28 samples) ---
        ("fin_01", "HDFC Bank Alerts", "alerts@hdfcbank.net", "Account Update: INR 4,250.00 debited via UPI", "Dear Customer, INR 4,250.00 has been debited from account XX4819 towards Merchant Payment on 02-Dec. Available balance: INR 52,180.40.", False, "auto", "finance"),
        ("fin_02", "ICICI Bank", "statements@icicibank.com", "Your Monthly Bank e-Statement for November 2026", "Your password-protected monthly account statement PDF is attached for your records.", True, "auto", "finance"),
        ("fin_03", "Zerodha", "no-reply@zerodha.com", "Contract Note & Equity Trade Summary", "Please find attached your equity contract note and ledger balance for today's NSE trades.", True, "auto", "finance"),
        ("fin_04", "Stripe Billing", "billing@stripe.com", "Invoice #INV-2026-8841 from CloudHost", "Payment of $29.00 succeeded for your monthly developer plan. Download your tax invoice receipt.", True, "auto", "finance"),
        ("fin_05", "Income Tax India", "donotreply@incometax.gov.in", "ITR Assessment & Tax Refund Intimation u/s 143(1)", "Your Income Tax Return for AY 2026-27 has been processed. Refund of Rs 6,400 credited to your bank account.", True, "auto", "finance"),
        ("fin_06", "SBI Card", "statements@sbicard.com", "Credit Card Bill Due Reminder - Minimum Due Rs 1,200", "Your SBI credit card statement total amount due is Rs 18,450.00. Pay before Dec 15 to avoid late fees.", False, "auto", "finance"),
        ("fin_07", "RazorpayX Payroll", "payroll@razorpay.com", "Salary Payslip for November 2026", "Your monthly salary has been credited and your itemized payslip with TDS deduction is available.", True, "auto", "finance|professional"),
        ("fin_08", "Groww Mutual Funds", "alerts@groww.in", "SIP Execution Confirmed: Nifty 50 Index Fund", "Your monthly SIP investment of Rs 5,000 has been processed and units allotted.", False, "auto", "finance"),
        ("fin_09", "AWS Billing", "no-reply-aws@amazon.com", "AWS Invoice Available - Account 491029", "Your monthly Amazon Web Services invoice totaling $14.82 is ready in the billing console.", False, "auto", "finance|professional"),
        ("fin_10", "PayPal", "service@paypal.com", "Receipt for your payment of $45.00 USD", "You sent a payment of $45.00 USD. Transaction ID: 8KL29104P. Review your transaction receipt.", False, "auto", "finance"),
        ("fin_11", "MSEB Electricity", "billing@mahadiscom.in", "Electricity Bill Generated - Consumer #90123", "Your monthly electricity bill of Rs 1,890 is due by Dec 18. Pay via netbanking or UPI.", False, "auto", "finance"),
        ("fin_12", "Axis Bank", "alerts@axisbank.com", "NEFT Credit of INR 25,000.00 received", "Your savings account has been credited with INR 25,000.00 via NEFT reference AX192837.", False, "auto", "finance"),
        ("fin_13", "LIC India", "premium@licindia.in", "Policy Premium Payment Receipt", "Thank you for paying your annual insurance premium of Rs 14,500. Official receipt attached.", True, "auto", "finance"),
        ("fin_14", "Google Cloud Billing", "CloudPlatform-noreply@google.com", "Monthly billing invoice & payment receipt", "Your payment method was charged $8.50 for Google Cloud API usage.", False, "auto", "finance"),
        ("fin_15", "EPFO India", "noreply@epfindia.gov.in", "Monthly PF Contribution Credited", "Your Employee Provident Fund contribution for November has been deposited into your UAN passbook.", False, "auto", "finance"),
        ("fin_16", "PhonePe", "no-reply@phonepe.com", "Payment successful: Rs 650 to Airtel Postpaid", "Your mobile postpaid bill payment succeeded. Reference ID: PP9982716.", False, "auto", "finance"),
        ("fin_17", "Kotak Mahindra Bank", "alerts@kotak.com", "FD Maturity Notification", "Your Fixed Deposit #FD99201 is maturing next week. Renew or withdraw principal plus interest.", False, "auto", "finance"),
        ("fin_18", "CDSL e-Voting", "evoting@cdslindia.com", "Consolidated Account Statement (CAS) for Nov", "Your monthly demat holdings and mutual fund consolidated statement is attached.", True, "auto", "finance"),
        ("fin_19", "Bajaj Finserv", "care@bajajfinserv.in", "EMI Auto-Debit Reminder", "Ensure sufficient balance for your upcoming EMI of Rs 3,400 scheduled on the 5th.", False, "auto", "finance"),
        ("fin_20", "QuickBooks", "quickbooks@notification.intuit.com", "Client Invoice Paid (#1042)", "Your freelance consulting invoice for Rs 35,000 has been paid via bank transfer.", False, "auto", "finance|professional"),
        ("fin_21", "OpenAI Billing", "noreply@tm.openai.com", "Your API credit balance receipt ($20.00)", "Thank you for topping up your developer API billing balance. Invoice PDF attached.", True, "auto", "finance"),
        ("fin_22", "NSDL NPS", "cra@nsdl.co.in", "NPS Tier-I Transaction Statement", "Contribution of Rs 4,000 has been invested into your PRAN retirement account.", False, "auto", "finance"),
        ("fin_23", "Airtel Payments", "ebill@airtel.in", "Airtel Fiber Broadband Bill - Rs 999", "Your broadband bill for billing cycle Nov 1-30 is ready. Auto-pay is active.", False, "auto", "finance"),
        ("fin_24", "Upstox", "support@upstox.com", "Quarterly Funds & Securities Settlement Statement", "Mandatory quarterly settlement ledger statement attached for your trading account.", True, "auto", "finance"),
        ("fin_25", "Wise Transfer", "noreply@wise.com", "Your USD to INR transfer is on its way", "Exchange rate locked: $500 converted to INR 42,100. Expected arrival within 4 hours.", False, "auto", "finance"),
        ("fin_26", "ClearTax", "support@cleartax.in", "GST & Tax Filing Summary Ready", "Review your quarterly tax computation summary before submission.", False, "auto", "finance"),
        ("fin_27", "Yes Bank", "alerts@yesbank.in", "UPI AutoPay Mandate Executed - Rs 499", "Recurring mandate executed for cloud storage subscription.", False, "auto", "finance"),
        ("fin_28", "American Express", "alerts@aexp.com", "Payment Received - Thank You", "We received your credit card payment of Rs 12,300. Updated available credit limit reflected.", False, "auto", "finance"),

        # --- EDUCATION (26 samples) ---
        ("edu_01", "Coursera", "no-reply@coursera.org", "Certificate Earned: Machine Learning Specialization", "Congratulations! You have successfully completed all modules and passed the final graded assignment.", True, "auto", "education"),
        ("edu_02", "Prof. R. Kulkarni", "r.kulkarni@college.edu", "CS402 Project Submission Deadline Extended", "Dear students, the final semester NLP project report and viva slides submission deadline is extended to Monday 5 PM.", False, "", "education"),
        ("edu_03", "NPTEL", "support@nptel.iitm.ac.in", "Week 8 Assignment & Exam Hall Ticket Released", "Download your NPTEL certification exam admit card and check your assigned test center.", False, "auto", "education"),
        ("edu_04", "Google Classroom", "no-reply@classroom.google.com", "New Assignment: Database Normalization Lab 5", "Instructor posted a new assignment due Friday 11:59 PM. Submit your SQL schema diagram.", False, "auto", "education"),
        ("edu_05", "edX", "notifications@edx.org", "Upcoming live lecture: Deep Learning with PyTorch", "Join module 4 live office hours tomorrow at 6 PM UTC with the teaching assistants.", False, "auto", "education"),
        ("edu_06", "University Exam Cell", "exams@unipune.ac.in", "Final Semester Timetable Published", "The theory and practical examination schedule for B.E. Computer Engineering is now posted.", True, "", "education"),
        ("edu_07", "Kaggle", "noreply@kaggle.com", "New course lesson unlocked: Feature Engineering", "Continue your Kaggle Learn progress and earn your micro-course completion badge.", False, "auto", "education"),
        ("edu_08", "Academic Library", "library@institute.edu", "Book Return Reminder: Designing Data-Intensive Applications", "Your borrowed library textbook is due for return or renewal in 3 days.", False, "auto", "education"),
        ("edu_09", "IEEE Student Branch", "ieee@college.edu", "Workshop on FastAPI & Distributed Systems", "Register for this Saturday's hands-on technical seminar in Auditorium 1. Certificates provided.", False, "", "education"),
        ("edu_10", "LeetCode", "no-reply@leetcode.com", "Weekly Contest 430 starts in 2 hours", "Sharpen your algorithms and dynamic programming skills in this Sunday's coding contest.", False, "auto", "education"),
        ("edu_11", "AWS Training", "training@aws.amazon.com", "Exam Registration Confirmed: AWS Solutions Architect", "Your proctored certification exam is scheduled for Dec 20 at 10:00 AM IST.", False, "auto", "education"),
        ("edu_12", "Canvas LMS", "notifications@instructure.com", "Grade Posted: Natural Language Processing Midterm", "Your exam score and TA rubric feedback have been published in Canvas.", False, "auto", "education"),
        ("edu_13", "Moodle Portal", "noreply@moodle.university.edu", "Quiz 3 opens tomorrow morning", "Complete the 30-minute SQL indexing quiz before Sunday evening.", False, "auto", "education"),
        ("edu_14", "DeepLearning.AI", "hello@deeplearning.ai", "New Short Course: Evaluating ML Systems", "Learn precision, recall, confusion matrices, and error analysis in this free 1-hour course.", False, "unsub", "education"),
        ("edu_15", "Registrar Office", "registrar@college.edu", "Transcript & Bonafide Request Approved", "Your official academic transcript is ready for collection from the student counter.", False, "", "education"),
        ("edu_16", "DataCamp", "support@datacamp.com", "Your weekly Python learning streak: 14 days!", "Keep practicing Pandas and Scikit-learn exercises to finish the Data Scientist track.", False, "auto", "education"),
        ("edu_17", "MIT OpenCourseWare", "ocw@mit.edu", "New lecture notes added for Linear Algebra", "Download updated problem sets and video lecture transcripts.", False, "unsub", "education"),
        ("edu_18", "Scholarship Committee", "scholarships@university.edu", "Merit Scholarship Renewal Documents Needed", "Submit your latest semester grade sheet to renew your tuition scholarship.", False, "", "education"),
        ("edu_19", "HackerEarth", "noreply@hackerearth.com", "College Hackathon Problem Statements Live", "Review the AI & Data Science tracks and submit your team abstract by Wednesday.", False, "auto", "education"),
        ("edu_20", "Dr. Meenakshi S", "meenakshi.s@iit.ac.in", "Research Paper Review Comments", "Attached are my annotations on your conference paper draft. Please revise Section 3 before submission.", True, "", "education|professional"),
        ("edu_21", "Microsoft Learn", "learn@microsoft.com", "Your Azure AI Fundamentals Certification Badge", "Share your verified digital credential on your resume and profile.", False, "auto", "education"),
        ("edu_22", "Overleaf", "noreply@overleaf.com", "Collaborator edited your LaTeX thesis project", "Your thesis advisor left two comments in Chapter 4: Methodology.", False, "auto", "education"),
        ("edu_23", "Piazza", "no-reply@piazza.com", "Instructor answered your question in CS301", "Read the clarification on gradient descent regularization in the course forum.", False, "auto", "education"),
        ("edu_24", "Duolingo", "hello@duolingo.com", "Don't lose your 21-day study streak!", "Spend 5 minutes practicing vocabulary today to stay on top of your leaderboard.", False, "auto", "education"),
        ("edu_25", "Student Hostel Office", "hostel@college.edu", "Winter semester hostel allotment & mess registration", "Complete your room renewal form on the student portal before Dec 15.", False, "", "education"),
        ("edu_26", "GeeksforGeeks", "courses@geeksforgeeks.org", "Live DSA Doubt Session Tonight at 8 PM", "Join your batch mentor to review graph traversal and sliding window problems.", False, "auto", "education"),

        # --- SHOPPING (26 samples) ---
        ("shop_01", "Amazon.in", "ship-confirm@amazon.in", "Shipped: Logitech MX Master 3S Wireless Mouse", "Your order #408-9281721 has shipped via Amazon Transportation Services and will arrive tomorrow by 9 PM.", False, "auto", "shopping"),
        ("shop_02", "Flipkart", "orders@flipkart.com", "Out for delivery: Mechanical Keyboard", "Your Flipkart order #OD4920182 is out for delivery today. Share OTP 4821 with the delivery executive.", False, "auto", "shopping"),
        ("shop_03", "Amazon.in", "auto-confirm@amazon.in", "Order Confirmed: USB-C Hub & HDMI Cable", "Thank you for your order! Estimated delivery: Friday, Dec 6. View tracking details in Your Orders.", False, "auto", "shopping"),
        ("shop_04", "Nykaa Order", "orders@nykaa.com", "Delivered: Your package was handed directly to you", "Order #NYK-88291 has been delivered. Rate your shopping experience.", False, "auto", "shopping"),
        ("shop_05", "BlueDart Express", "tracking@bluedart.com", "Shipment Tracking Update - Waybill 782910384", "Your parcel from Apple Store India has departed the Mumbai hub and is in transit.", False, "auto", "shopping"),
        ("shop_06", "Myntra Orders", "orders@myntra.com", "Return Picked Up & Refund Initiated", "Your returned running shoes were picked up. Refund of Rs 3,299 will reflect within 3-5 business days.", False, "auto", "shopping|finance"),
        ("shop_07", "Apple Store", "yourorder@apple.com", "We're processing your order W91028374", "Your MacBook sleeve order is being prepared for shipment. Invoice attached once dispatched.", False, "auto", "shopping"),
        ("shop_08", "BigBasket", "care@bigbasket.com", "Grocery Order Delivered at Doorstep", "Your morning milk, fruits, and pantry items have been delivered. Check your itemized bill.", False, "auto", "shopping"),
        ("shop_09", "Blinkit", "orders@blinkit.com", "Order Invoice #BLK-901283", "Thanks for ordering with Blinkit! Your 10-minute delivery receipt is attached.", True, "auto", "shopping|finance"),
        ("shop_10", "Delhivery", "no-reply@delhivery.com", "Parcel Arrived at Local Delivery Center", "Tracking ID DL99817263 is scheduled for delivery tomorrow between 10 AM and 6 PM.", False, "auto", "shopping"),
        ("shop_11", "IKEA India", "orders@ikea.in", "Order Confirmation & Assembly Slot", "Your Markus office chair and desk lamp are scheduled for delivery on Saturday.", False, "auto", "shopping"),
        ("shop_12", "Ajio", "support@ajio.com", "Exchange Request Approved for Order #AJ88271", "Your replacement size M jacket will be delivered at the time of pickup.", False, "auto", "shopping"),
        ("shop_13", "Zara Online", "noreply@zara.com", "Your e-receipt from Zara Store", "Thank you for shopping with us. Download your electronic purchase receipt.", True, "auto", "shopping"),
        ("shop_14", "1mg Tata", "orders@1mg.com", "Medicines & Vitamin Order Dispatched", "Your pharmacy order #1MG-44812 has been packed and dispatched via courier.", False, "auto", "shopping"),
        ("shop_15", "Boat Lifestyle", "support@boat-lifestyle.com", "Warranty Registration Confirmed", "Your wireless earbuds serial #BT99210 are registered for 1-year manufacturer warranty.", False, "auto", "shopping"),
        ("shop_16", "Croma Orders", "orders@croma.com", "Ready for Store Pickup: Samsung 27-inch Monitor", "Bring your order confirmation code and photo ID to pick up your item at the store.", False, "auto", "shopping"),
        ("shop_17", "Licious", "care@licious.in", "Order Delivered: Fresh Seafood & Chicken", "Delivered chilled at your doorstep. Enjoy your meal!", False, "auto", "shopping"),
        ("shop_18", "Steam Store", "noreply@steampowered.com", "Thank you for your Steam purchase!", "Receipt for your game purchase on Steam. Transaction details included below.", False, "auto", "shopping|finance"),
        ("shop_19", "Pepperfry", "orders@pepperfry.com", "Dispatch Notification: Bookshelf", "Your furniture order has been dispatched from our warehouse with tracking ID PF8821.", False, "auto", "shopping"),
        ("shop_20", "FirstCry", "orders@firstcry.com", "Shipment Delayed by 24 Hours", "Due to weather conditions, your parcel delivery is rescheduled to tomorrow.", False, "auto", "shopping"),
        ("shop_21", "Etsy", "transaction@etsy.com", "Your Etsy order from CraftStudio has shipped!", "Seller added USPS tracking information for your handmade leather notebook.", False, "auto", "shopping"),
        ("shop_22", "Swiggy Instamart", "receipts@swiggy.in", "Instamart Order Delivered - Summary", "Your household essentials order was delivered in 12 minutes.", False, "auto", "shopping"),
        ("shop_23", "Zepto", "no-reply@zeptonow.com", "Your Zepto Order #ZPT-5519 Receipt", "Total paid Rs 412 via UPI. Thank you for ordering.", False, "auto", "shopping"),
        ("shop_24", "Amazon.in", "return@amazon.in", "Refund Processed for Order #402-1192837", "Your refund of Rs 1,499 has been issued back to your original payment method.", False, "auto", "shopping|finance"),
        ("shop_25", "Decathlon Orders", "orders@decathlon.in", "Click & Collect Order Ready", "Your trekking backpack is ready at the Wakad store pickup desk.", False, "auto", "shopping"),
        ("shop_26", "Apple App Store", "no_reply@email.apple.com", "Your receipt from Apple", "Invoice for your annual cloud storage subscription and app purchase.", False, "auto", "shopping|finance"),

        # --- TRAVEL (24 samples) ---
        ("trav_01", "IndiGo Airlines", "reservations@goindigo.in", "Flight Itinerary & Web Check-in: 6E-512 PNQ to BLR", "Your IndiGo flight departs Pune at 07:45 AM on Dec 14. PNR: X7K9M2. Attached is your boarding pass and e-ticket.", True, "auto", "travel"),
        ("trav_02", "IRCTC eTicketing", "ticketadmin@irctc.co.in", "Electronic Reservation Slip - Train 12124 Deccan Queen", "PNR Number: 8429104821. Coach C3 Seat 24 Confirmed. Boarding Pune Jn at 07:15 AM.", True, "auto", "travel"),
        ("trav_03", "Booking.com", "noreply@booking.com", "Booking Confirmed: Treebo Trend Hotel, Bengaluru", "Check-in: Dec 14, 12:00 PM. Check-out: Dec 16, 11:00 AM. Confirmation #391029481.", False, "auto", "travel"),
        ("trav_04", "Air India", "eticket@airindia.com", "Schedule Change Alert for Flight AI-804", "Your departure time has been updated by 25 minutes. Review your revised itinerary.", False, "auto", "travel"),
        ("trav_05", "RedBus", "tickets@redbus.in", "Bus Ticket Confirmed: Pune to Mumbai Volvo AC", "Boarding point: Wakad Bridge at 10:30 PM. Seat 14W. Conductor contact included.", False, "auto", "travel"),
        ("trav_06", "Uber Receipts", "uber.india@uber.com", "Your Friday morning trip with Uber", "Trip fare Rs 342.10 from Baner to Pune Airport. Distance 18.4 km. Receipt attached.", False, "auto", "travel|finance"),
        ("trav_07", "Airbnb Reservations", "automated@airbnb.com", "Check-in instructions for your Goa villa", "Your host shared the gate keypad code and WiFi password ahead of your arrival tomorrow.", False, "auto", "travel"),
        ("trav_08", "Vistara", "no-reply@airvistara.com", "Web Check-in Open for Flight UK-852", "Select your preferred window or aisle seat and download your mobile boarding pass.", False, "auto", "travel"),
        ("trav_09", "MakeMyTrip Hotels", "bookings@makemytrip.com", "Hotel Voucher #MMT9928172", "Present the attached voucher at hotel reception during check-in.", True, "auto", "travel"),
        ("trav_10", "Ola Cabs", "noreply@olacabs.com", "Ride Invoice: Airport Drop", "Total billed Rs 485 for your Ola Prime Sedan airport transfer.", False, "auto", "travel|finance"),
        ("trav_11", "VFS Global", "donotreply@vfsglobal.com", "Visa Application Appointment Confirmation", "Your Schengen visa biometric appointment is confirmed for Jan 8 at 9:30 AM.", False, "auto", "travel"),
        ("trav_12", "Marriott Bonvoy", "reservations@marriott.com", "Your Upcoming Stay at Courtyard Marriott", "We look forward to welcoming you this weekend. Mobile check-in is now available.", False, "auto", "travel"),
        ("trav_13", "Goibibo", "bookings@goibibo.com", "Flight Ticket Cancellation & Refund Initiated", "Your flight booking #GB88219 has been cancelled per your request.", False, "auto", "travel|finance"),
        ("trav_14", "Akasa Air", "bookings@akasaair.com", "Your Boarding Pass is Ready - QP 1341", "Arrive at Terminal 1 at least 2 hours prior to departure. Bag drop closes 60 mins before flight.", True, "auto", "travel"),
        ("trav_15", "TripAdvisor", "noreply@tripadvisor.com", "Tour Confirmation: Jaipur Heritage Walk", "Meeting point: Hawa Mahal East Gate at 8:00 AM with your local guide.", False, "auto", "travel"),
        ("trav_16", "Savaari Car Rentals", "bookings@savaari.com", "Driver & Cab Details Assigned", "Your outstation Innova driver Ramesh will pick you up at 6:00 AM.", False, "auto", "travel"),
        ("trav_17", "Agoda", "no-reply@agoda.com", "Free Cancellation Deadline Reminder", "Your hotel booking in Manali enters the non-refundable window in 48 hours.", False, "auto", "travel"),
        ("trav_18", "SpiceJet", "itinerary@spicejet.com", "E-Ticket & Baggage Allowance Details", "PNR: SJ9182. Cabin baggage 7kg and check-in baggage 15kg included.", True, "auto", "travel"),
        ("trav_19", "KSRTC", "ebooking@ksrtc.in", "Bus Reservation Ticket - Airavat Club Class", "Journey from Bengaluru Kempegowda Terminal to Mysuru confirmed.", False, "auto", "travel"),
        ("trav_20", "Skyscanner Alerts", "alerts@skyscanner.net", "Flight price dropped by 18% for DEL-BOM", "Round-trip fares for your watched travel dates in January are now lower.", False, "unsub", "travel|promotions"),
        ("trav_21", "Zoomcar", "support@zoomcar.com", "Self-Drive Car Booking Confirmed", "Pick up your Baleno from HSR Hub tomorrow at 9 AM. Upload driving license if pending.", False, "auto", "travel"),
        ("trav_22", "Emirates", "confirmations@emirates.com", "Manage your upcoming international flight EK-507", "Review passport details, meal preferences, and terminal transfer info.", False, "auto", "travel"),
        ("trav_23", "RailYatri", "updates@railyatri.in", "Live Train Status & Coach Position Alert", "Train 12951 Rajdhani Express is running on time. Platform 4 expected.", False, "auto", "travel"),
        ("trav_24", "Oyo Rooms", "bookings@oyorooms.com", "Reservation Confirmed - Check-in Today", "Show booking ID OY8829 at the front desk. Early check-in subject to availability.", False, "auto", "travel"),

        # --- PROFESSIONAL (26 samples) ---
        ("prof_01", "GitHub", "notifications@github.com", "[MailMind/backend] Pull Request #42: Add Alembic migrations", "Reviewer @siddharth requested changes on schema index naming in email_models.py. View diff on GitHub.", False, "auto", "professional"),
        ("prof_02", "Jira Cloud", "jira@company.atlassian.net", "[MM-118] Assigned to you: Implement Gmail history sync", "Sprint 4 ticket MM-118 priority High was moved to In Progress by Engineering Lead.", False, "auto", "professional"),
        ("prof_03", "Rohan Kulkarni (Work)", "rohan.k@company.com", "Re: Q4 API Latency Review & Architecture Notes", "Thanks for sharing the PostgreSQL query plan. Let's review the indexing strategy in tomorrow's 10 AM standup.", False, "", "professional"),
        ("prof_04", "Google Calendar", "calendar-notification@google.com", "Invitation: Weekly Engineering Architecture Sync @ Thu 11am", "Meeting link: https://meet.google.com/xyz-1234-abc. Agenda: FastAPI service boundaries and deployment.", False, "auto", "professional"),
        ("prof_05", "Slack Digest", "feedback@slack.com", "Unread messages in #backend-platform and #deployments", "You have 4 new mentions regarding the staging server PostgreSQL migration.", False, "auto", "professional"),
        ("prof_06", "PagerDuty / Sentry", "noreply@sentry.io", "[Production Alert] Elevated HTTP 502 rate on /api/v1/sync", "Sentry detected 12 occurrences of TimeoutError in the worker pool over the last 10 minutes.", False, "auto", "professional"),
        ("prof_07", "Confluence", "confluence@company.atlassian.net", "Page updated: Onboarding Runbook & API Style Guide", "DevOps team updated deployment environment variables and Docker healthcheck specs.", False, "auto", "professional"),
        ("prof_08", "Client: Acme Corp", "vp.eng@acmecorp.com", "Deliverable Sign-off & Next Milestone Scope", "We tested the staging dashboard and approve Milestone 2. Let's align on Milestone 3 timeline on Wednesday.", False, "", "professional"),
        ("prof_09", "GitLab", "gitlab@gitlab.company.com", "Pipeline #9821 failed on branch feature/ml-eval", "Unit test test_leakage_guard failed in stage pytest. Inspect CI job logs.", False, "auto", "professional"),
        ("prof_10", "Zoom Workplace", "no-reply@zoom.us", "Cloud recording available: Sprint Retrospective", "The meeting recording and automated transcript from today's sprint review are ready.", False, "auto", "professional"),
        ("prof_11", "AWS Health", "health@aws.amazon.com", "Scheduled RDS PostgreSQL Maintenance Window", "Planned minor engine patch for ap-south-1 database instance on Sunday 02:00 UTC.", False, "auto", "professional"),
        ("prof_12", "Linear", "notifications@linear.app", "Comment on ENG-204: Token refresh edge case", "Added regression test details and updated acceptance criteria for OAuth token expiry.", False, "auto", "professional"),
        ("prof_13", "Legal & Compliance", "legal@company.com", "Annual Information Security Policy Acknowledgement", "All engineering staff must review and sign the updated data privacy policy by Dec 20.", False, "", "professional"),
        ("prof_14", "Datadog Monitor", "alerts@datadoghq.com", "[Recovered] CPU utilization back under 65% on api-node-2", "Autoscaling resolved the traffic spike cleanly.", False, "auto", "professional"),
        ("prof_15", "Figma Comments", "comments@figma.com", "Designer @meera mentioned you in Dashboard v2", "Updated the email category badge contrast and responsive mobile drawer specs.", False, "auto", "professional"),
        ("prof_16", "Vercel", "notifications@vercel.com", "Production Deployment Ready: mailmind-web", "Commit 8a2f91c built in 34s with zero TypeScript errors.", False, "auto", "professional"),
        ("prof_17", "Trello", "do-not-reply@trello.com", "Due soon: API Contract Documentation", "Card assigned to you on Product Roadmap board is due tomorrow.", False, "auto", "professional"),
        ("prof_18", "Hrushikesh Patil", "hrushi@partnertech.io", "Proposal for Data Pipeline Integration", "Attaching our technical architecture proposal and timeline estimate for your review.", True, "", "professional"),
        ("prof_19", "Docker Hub", "no-reply@docker.com", "Automated image vulnerability scan summary", "Base image python:3.13-slim scan completed with 0 critical CVEs.", False, "auto", "professional"),
        ("prof_20", "Postman", "team@postman.com", "Workspace collection updated: MailMind API v1", "Shared environment variables and new endpoint test assertions added.", False, "auto", "professional"),
        ("prof_21", "IT Helpdesk", "it-support@company.com", "VPN Certificate Renewal Completed", "Ticket #IT-4421 closed. Verify your staging SSH access works.", False, "", "professional"),
        ("prof_22", "Google Docs", "comments-noreply@docs.google.com", "Comment on 'System Design Doc - Phase 2'", "Team lead suggested separating the job source rate-limiter into its own service.", False, "auto", "professional"),
        ("prof_23", "Cloudflare", "noreply@cloudflare.com", "DNS & SSL Certificate Renewed for api.domain.dev", "Automatic edge SSL certificate renewal succeeded.", False, "auto", "professional"),
        ("prof_24", "Asana", "notifications@asana.com", "5 tasks due this week in Engineering", "Review your assigned tasks before Friday sprint demo.", False, "auto", "professional"),
        ("prof_25", "npm Registry", "support@npmjs.com", "Package published: @mailmind/ui-tokens@1.0.2", "A new version of your team package was published.", False, "auto", "professional"),
        ("prof_26", "Engineering Manager", "manager@company.com", "1:1 Meeting Notes & Career Growth Goals", "Here are the action items we agreed on during today's 1:1 check-in.", False, "", "professional"),

        # --- SOCIAL (24 samples) ---
        ("soc_01", "LinkedIn", "notifications-noreply@linkedin.com", "Ananya Verma accepted your invitation to connect", "You and Ananya Verma are now 1st-degree connections. View their profile or send a message.", False, "unsub", "social"),
        ("soc_02", "Instagram", "no-reply@mail.instagram.com", "rohan_travels tagged you in a photo", "See the new photo and 4 comments on Instagram.", False, "auto", "social"),
        ("soc_03", "X (Twitter)", "notify@x.com", "3 people liked your reply on Python 3.13 performance", "Check out the conversation and new followers on X.", False, "auto", "social"),
        ("soc_04", "Discord", "noreply@discord.com", "You have 12 unread mentions in Python India server", "Developers are discussing FastAPI async patterns in #help-python.", False, "auto", "social"),
        ("soc_05", "Meetup", "info@meetup.com", "Reminder: Pune Python & AI Builders Meetup tomorrow", "You RSVPed Going! Doors open at 6:00 PM at Baner Coworking Hub.", False, "auto", "social"),
        ("soc_06", "Reddit", "noreply@redditmail.com", "Trending in r/MachineLearning and r/Python", "Top post today: Benchmarking TF-IDF vs Linear classifiers on noisy text.", False, "unsub", "social"),
        ("soc_07", "Facebook", "notification@facebookmail.com", "Karan sent you a friend request", "Confirm or delete friend request and see mutual friends.", False, "auto", "social"),
        ("soc_08", "Strava", "no-reply@strava.com", "Priya gave you kudos on your Morning 5K Run!", "See your weekly running leaderboard and club updates.", False, "auto", "social"),
        ("soc_09", "Goodreads", "no-reply@goodreads.com", "Friends are reading Project Hail Mary", "See new book reviews and reading challenge updates from your friends.", False, "unsub", "social"),
        ("soc_10", "LinkedIn", "messages-noreply@linkedin.com", "You appeared in 18 searches this week", "See who viewed your LinkedIn profile and trending posts in your network.", False, "unsub", "social"),
        ("soc_11", "YouTube", "noreply@youtube.com", "New video from 3Blue1Brown: Visualizing Attention", "Watch the new upload and join the community discussion.", False, "unsub", "social"),
        ("soc_12", "Quora Digest", "digest-noreply@quora.com", "Popular answers in Software Engineering", "What makes a backend portfolio project stand out to senior engineers?", False, "unsub", "social"),
        ("soc_13", "Eventbrite", "orders@eventbrite.com", "Your RSVP is confirmed: Open Source Summit", "Show your QR ticket at the registration desk on Saturday.", True, "auto", "social"),
        ("soc_14", "Twitch", "no-reply@twitch.tv", "TechStreamer is live now: Building a compiler in Python", "Join the live stream chat with 400 viewers.", False, "auto", "social"),
        ("soc_15", "Medium Daily Digest", "noreply@medium.com", "Stories for you: Scaling SQLite & PostgreSQL", "Curated articles from Towards Data Science and Better Programming.", False, "unsub", "social"),
        ("soc_16", "Luma Events", "invites@lu.ma", "You're on the guest list for GenAI Hack Night", "Calendar invite and venue map attached for Friday evening.", False, "auto", "social"),
        ("soc_17", "Pinterest", "pinbot@explore.pinterest.com", "New desk setup & minimalist UI inspiration pins", "Explore boards curated based on your saved pins.", False, "unsub", "social"),
        ("soc_18", "Threads", "no-reply@threads.net", "New replies to your thread", "See who joined the discussion on developer tooling.", False, "auto", "social"),
        ("soc_19", "Spotify Community", "community@spotify.com", "Your friend shared a playlist with you", "Listen to 'Late Night Coding Beats' curated by Vikram.", False, "auto", "social"),
        ("soc_20", "GitHub Community", "noreply@github.com", "New discussion reply in fastapi/fastapi", "A maintainer answered your question in GitHub Discussions.", False, "auto", "social|professional"),
        ("soc_21", "Chess.com", "hello@chess.com", "It's your turn in Daily Match vs Arjun", "You have 18 hours remaining to make your move.", False, "auto", "social"),
        ("soc_22", "WhatsApp Community", "noreply@whatsapp.com", "Community announcement summary", "Check pinned event updates from your alumni group.", False, "auto", "social"),
        ("soc_23", "Clubhouse", "hello@clubhouse.com", "Live room starting: Startup Engineering Q&A", "People you follow are speaking in this audio room.", False, "auto", "social"),
        ("soc_24", "Letterboxd", "noreply@letterboxd.com", "Siddharth reviewed Dune: Part Two", "See your friends' latest film ratings and watchlists.", False, "auto", "social"),

        # --- SECURITY (26 samples) ---
        ("sec_01", "Google", "no-reply@accounts.google.com", "Security alert: New sign-in on Linux Chrome", "Your Google Account was just signed in to from a new Linux device. If this was you, you don't need to do anything. Otherwise secure your account immediately.", False, "auto", "security"),
        ("sec_02", "GitHub", "noreply@github.com", "[GitHub] Sudo mode verification code: 849201", "Please enter this one-time verification code to authorize adding a new SSH key to your GitHub account.", False, "auto", "security|professional"),
        ("sec_03", "HDFC NetBanking", "alerts@hdfcbank.net", "OTP for online card transaction: 591827", "591827 is your One-Time Password (OTP) valid for 5 minutes. Do not share this OTP with anyone.", False, "auto", "security|finance"),
        ("sec_04", "Google Cloud", "CloudPlatform-noreply@google.com", "New OAuth 2.0 Client Secret Created", "A new OAuth credential was created in your Google Cloud project MailMind-Dev.", False, "auto", "security|professional"),
        ("sec_05", "Amazon Security", "account-update@amazon.in", "Two-step verification OTP: 726190", "Use verification code 726190 to complete your Amazon login. If you did not request this, reset your password.", False, "auto", "security"),
        ("sec_06", "Microsoft Account", "account-security-noreply@accountprotection.microsoft.com", "Microsoft account security code", "Your single-use security code is 491028. Never share it over phone or email.", False, "auto", "security"),
        ("sec_07", "Apple ID", "noreply@email.apple.com", "Your Apple ID password was recently changed", "Your password was updated from a MacBook Pro in Pune. Contact Apple Support if unauthorized.", False, "auto", "security"),
        ("sec_08", "Cloudflare", "noreply@cloudflare.com", "2FA Backup Codes Downloaded", "Two-factor authentication recovery codes were accessed on your account.", False, "auto", "security"),
        ("sec_09", "LinkedIn Security", "security-noreply@linkedin.com", "Verify your email login attempt (PIN: 339182)", "Enter this 6-digit verification PIN to confirm sign-in from a new browser.", False, "auto", "security"),
        ("sec_10", "Proton Account", "notify@proton.me", "New recovery email verification", "Confirm this verification code 992014 to link your recovery address.", False, "auto", "security"),
        ("sec_11", "Bitwarden", "no-reply@bitwarden.com", "New Device Logged Into Bitwarden Vault", "A new login occurred from Firefox on Ubuntu. Review active sessions if unfamiliar.", False, "auto", "security"),
        ("sec_12", "AWS IAM", "no-reply@signin.aws.amazon.com", "Root User Sign-In Detected", "Alert: Your AWS root user signed in at 14:22 UTC from IP 103.xx.xx.xx.", False, "auto", "security"),
        ("sec_13", "Discord Security", "noreply@discord.com", "Verify login location from Pune, India", "Click the verify link only if you attempted to log in just now.", False, "auto", "security"),
        ("sec_14", "Stripe Security", "security@stripe.com", "API Key Rotated & Webhook Secret Updated", "Your restricted API key was updated by an administrator.", False, "auto", "security"),
        ("sec_15", "Okta Verify", "noreply@okta.com", "MFA Enrollment Confirmation", "Your hardware security key was enrolled as a multi-factor authentication method.", False, "auto", "security"),
        ("sec_16", "Dropbox", "no-reply@dropbox.com", "Reset your Dropbox password", "We received a password reset request for your account. The link expires in 30 minutes.", False, "auto", "security"),
        ("sec_17", "1Password", "support@1password.com", "Secret Key & Account Sign-in Alert", "A new browser was authorized using your Secret Key.", False, "auto", "security"),
        ("sec_18", "npm Security", "security@npmjs.com", "Two-factor authentication token generated", "A granular access token with read/publish scope was generated.", False, "auto", "security"),
        ("sec_19", "Auth0", "no-reply@auth0.com", "Suspicious IP blocked on tenant login", "Multiple failed login attempts were automatically blocked by brute-force protection.", False, "auto", "security"),
        ("sec_20", "Zerodha Security", "alerts@zerodha.com", "New Kite Login Notification + TOTP Verification", "Successful 2FA login via TOTP authenticator app.", False, "auto", "security|finance"),
        ("sec_21", "OpenAI", "noreply@tm.openai.com", "Password Reset Verification Code: 182930", "Use this code to reset your password. Do not forward this email.", False, "auto", "security"),
        ("sec_22", "PayPal Security", "service@paypal.com", "New authorized device added to your wallet", "Review trusted devices in your security settings if you do not recognize this Chrome session.", False, "auto", "security"),
        ("sec_23", "Slack Security", "feedback@slack.com", "Magic sign-in code: 618-294", "Enter this temporary confirmation code to access your workspace.", False, "auto", "security"),
        ("sec_24", "DigitalOcean", "support@digitalocean.com", "SSH Public Key Added to Droplet", "A new SSH key named dev-laptop was added to your cloud account.", False, "auto", "security"),
        ("sec_25", "Supabase", "noreply@mail.app.supabase.io", "Confirm your email address & security token", "Verify your email ownership to activate MFA protection on your organization.", False, "auto", "security"),
        ("sec_26", "UIDAI Aadhaar", "alerts@uidai.gov.in", "Aadhaar Authentication History Alert", "Your Aadhaar biometric/OTP authentication succeeded at 11:05 AM.", False, "auto", "security"),

        # --- SPAM (26 samples) ---
        ("spam_01", "Lottery Claims Dept", "winner-claim@prize-intl-win.biz", "CONGRATULATIONS YOU WON $2,500,000 CASH PRIZE!!!", "You have been randomly selected as our grand lucky draw winner! Reply immediately with bank account number and processing fee to claim.", False, "", "spam"),
        ("spam_02", "Urgent Account Desk", "verify-security@paypa1-support-alert.xyz", "URGENT: Your account will be suspended in 2 hours", "Click here immediately to verify your credit card CVV and password or lose permanent access to your funds.", False, "", "spam"),
        ("spam_03", "Crypto Profit Bot", "guaranteed-roi@cryptomining-fast.info", "Make $5,000 daily automated crypto arbitrage!!", "Guaranteed 300% returns in 48 hours zero risk! Deposit Bitcoin now to activate VIP signal bot.", False, "", "spam"),
        ("spam_04", "Prince Al-Mansoor", "beneficiary@royal-trust-transfer.org", "Confidential Business Proposal $18.5 Million Inheritance", "Dear Beloved Friend, I seek a trustworthy foreign partner to transfer unclaimed estate funds for 30% commission.", False, "", "spam"),
        ("spam_05", "Cheap Meds Online", "sales@discount-pharmacy-rx.ru", "Buy prescription pills 90% cheaper no prescription needed", "Fast discreet worldwide shipping! Click link for instant checkout.", False, "", "spam"),
        ("spam_06", "SEO Agency Blast", "leads@rank1google-fast.biz", "Guaranteed #1 Google Ranking in 7 Days!!", "Dear Sir/Madam, your website is losing customers. Buy 10,000 backlinks for just $49 today!", False, "", "spam"),
        ("spam_07", "Fake FedEx Parcel", "tracking@fedex-customs-fee-hold.top", "Package held at customs - pay $3.99 release fee now", "Your parcel cannot be delivered until you enter your debit card PIN at our verification portal.", False, "", "spam"),
        ("spam_08", "Instant Loan Approval", "loans@cash-instant-nobank.club", "PRE-APPROVED Rs 10,00,000 Instant Personal Loan NO CIBIL CHECK", "Zero documents! Transfer Rs 2,500 registration charge today to disburse funds in 10 minutes.", False, "", "spam"),
        ("spam_09", "Hot Singles Network", "dates@local-flirt-club.net", "3 lonely singles near your area want to chat tonight", "Click here to view private photos and verify age free!", False, "", "spam"),
        ("spam_10", "Fake Tax Refund", "refund@irs-gov-claim-bonus.cc", "Unclaimed Stimulus Refund Waiting - Enter SSN & Card", "Verify your identity within 24 hours to receive your direct deposit bonus.", False, "", "spam"),
        ("spam_11", "Work From Home Scam", "hr@easy-money-typing.xyz", "Earn Rs 8,000 per hour copying text from home!!", "No skills required! Pay Rs 999 starter kit deposit on WhatsApp to start earning today.", False, "", "spam"),
        ("spam_12", "Domain Renewal Scam", "billing@domain-expire-notice.biz", "FINAL WARNING: Renew your domain for $199 immediately", "Failure to pay before tonight will permanently delete your web presence.", False, "", "spam"),
        ("spam_13", "Fake Netflix Billing", "support@netfIix-update-card.site", "Your membership payment declined - Update billing details", "Follow this external link and re-enter your card number to avoid cancellation.", False, "", "spam"),
        ("spam_14", "Bulk Email List Seller", "lists@b2b-scraped-emails.co", "Buy 50 Million Verified CEO & HR Emails for $99", "Blast unlimited cold campaigns with our scraped database!", False, "", "spam"),
        ("spam_15", "Miracle Weight Loss", "keto@burnfat-overnight.shop", "Lose 15kg in 10 days without exercise! Doctors shocked!", "Secret herbal gummy melts belly fat while you sleep. Order risk-free bottle now!", False, "", "spam"),
        ("spam_16", "Fake Apple Support", "alert@icloud-locked-unlock.top", "Your iCloud storage is hacked! Call toll-free immediately", "Enter your Apple ID passcode to prevent remote data wipe.", False, "", "spam"),
        ("spam_17", "Casino Bonus", "vip@lucky-spin-jackpot777.bet", "Claim 500 FREE SPINS + 400% Cash Deposit Bonus!", "Win real cash instantly on slots and roulette. No deposit verification!", False, "", "spam"),
        ("spam_18", "Fake CEO Wire Request", "ceo.office.urgent99@gmail.com", "Urgent confidential gift cards purchase needed", "Are you at your desk? Buy 5 Apple gift cards right now and send me the codes, I am in a meeting.", False, "", "spam"),
        ("spam_19", "Replica Luxury Watches", "sales@swiss-rolex-clone.cn", "AAA Luxury Watches 95% OFF Factory Direct", "Rolex and Omega clones starting $79 with free express shipping.", False, "", "spam"),
        ("spam_20", "Fake Microsoft Virus", "warning@windows-defender-alert.pw", "CRITICAL TROJAN DETECTED ON YOUR PC", "Call our certified technician immediately to prevent banking theft.", False, "", "spam"),
        ("spam_21", "Malicious Invoice Zip", "accounts@unknown-supplier99.ru", "Overdue Invoice #99821 - Open Attached Archive Immediately", "Urgent legal notice: review attached zip file for unpaid balance.", True, "", "spam"),
        ("spam_22", "Clickbait Survey", "rewards@win-iphone17-free.club", "You were chosen to win a brand new iPhone! Complete 2-min survey", "Just pay $1.95 shipping on your credit card to claim your prize!", False, "", "spam"),
        ("spam_23", "Telegram Pump Group", "signals@moonshot-100x.io", "Next 100x Coin Signal Dropping in 1 Hour!!", "Join VIP channel now before the whale pump starts!", False, "", "spam"),
        ("spam_24", "Fake Bank KYC", "kyc-update@sbi-online-verify.tk", "Dear Customer your PAN KYC expired account blocked today", "Update Aadhaar and ATM PIN via this short link immediately.", False, "", "spam"),
        ("spam_25", "Penny Stock Tip", "insider@hot-stock-picks.biz", "URGENT BUY ALERT: Stock set to surge 500% Monday morning", "Insider merger announcement leaked! Buy shares before market opens.", False, "", "spam"),
        ("spam_26", "Fake WhatsApp Gold", "upgrade@whatsapp-gold-vip.net", "Activate Exclusive Gold Features Now", "Click to install the special edition APK for hidden emojis.", False, "", "spam"),

        # --- OTHERS (24 samples) ---
        ("oth_01", "Municipal Water Dept", "notices@pmc.gov.in", "Scheduled Water Supply Maintenance on Thursday", "Water supply in Ward 14 will remain suspended between 10 AM and 4 PM for pipeline repair.", False, "auto", "others"),
        ("oth_02", "Housing Society Committee", "secretary@greenwoodsociety.in", "Annual General Meeting & Lift Maintenance Notice", "Residents are requested to attend the society AGM on Sunday at 10:30 AM in the clubhouse.", False, "", "others"),
        ("oth_03", "Apollo Diagnostics", "reports@apollodiagnostics.in", "Your Annual Health Checkup Lab Report is Ready", "Attached is your encrypted PDF blood test report. Use your date of birth to open.", True, "auto", "others"),
        ("oth_04", "Google Feedback", "research@google.com", "Share your 2-minute feedback on Chrome usability", "Help us improve developer tools by participating in a short voluntary product survey.", False, "unsub", "others"),
        ("oth_05", "Indane Gas", "no-reply@indane.co.in", "LPG Cylinder Refill Booking Confirmed", "Booking #IN-992018 accepted. Delivery expected within 2 working days.", False, "auto", "others"),
        ("oth_06", "Passport Seva", "passport.admin@passportindia.gov.in", "Police Verification Status Updated", "Your passport application file #PN2061928 has moved to printing stage.", False, "auto", "others"),
        ("oth_07", "Cult.fit Center", "care@cult.fit", "Your Gym Membership Freeze Request Confirmed", "Your membership has been paused for 14 days as requested.", False, "auto", "others"),
        ("oth_08", "Pet Care Clinic", "appointments@happypawsvet.in", "Vaccination Reminder for Bruno", "Annual rabies booster shot is due next Tuesday. Call to confirm your slot.", False, "", "others"),
        ("oth_09", "Weather Alert India", "alerts@imd.gov.in", "Heavy Rainfall Advisory for Western Maharashtra", "Plan outdoor commutes carefully over the next 48 hours.", False, "auto", "others"),
        ("oth_10", "Car Service Center", "service@hondacare.in", "Periodic 20,000 km Service Reminder", "Schedule your vehicle inspection and oil change before the end of the month.", False, "auto", "others"),
        ("oth_11", "Dentist Clinic", "desk@smiledental.in", "Appointment Confirmed: Tomorrow 5:30 PM", "Reminder for your dental cleaning appointment with Dr. Mehta.", False, "", "others"),
        ("oth_12", "Postal Department", "updates@indiapost.gov.in", "Registered Speed Post Delivered", "Article #EM92817263IN was delivered to recipient address.", False, "auto", "others"),
        ("oth_13", "Internet Service Provider", "noc@actcorp.in", "Scheduled Fiber Maintenance Window 1 AM - 3 AM", "Brief broadband connectivity interruption expected during overnight upgrade.", False, "auto", "others"),
        ("oth_14", "Blood Bank", "donors@redcross.org", "Thank you for your voluntary blood donation", "Your donation certificate is attached. We truly appreciate your contribution.", True, "auto", "others"),
        ("oth_15", "Urban Company", "bookings@urbancompany.com", "AC Servicing Technician Assigned", "Technician Suresh will arrive between 2 PM and 3 PM today.", False, "auto", "others"),
        ("oth_16", "Library Newsletter", "info@citylibrary.org", "Holiday Hours & New Fiction Arrivals", "The public library will remain closed on Republic Day.", False, "unsub", "others"),
        ("oth_17", "Coworking Desk", "frontdesk@wework.co.in", "Visitor Pass Approved for Guest Arrival", "Your guest QR pass has been sent for today's visit.", False, "auto", "others"),
        ("oth_18", "Laundry Service", "care@laundrymate.in", "Dry Cleaning Ready for Delivery", "Your 4 garments have been cleaned and pressed.", False, "auto", "others"),
        ("oth_19", "Driving School", "info@marutidrivingschool.com", "DL Test Slot Confirmation at RTO", "Bring original learner license and Aadhaar card at 9:00 AM.", False, "", "others"),
        ("oth_20", "Charity Foundation", "updates@akshayapatra.org", "Quarterly Impact Update", "Thank you for supporting midday school meals across 12 states.", False, "unsub", "others"),
        ("oth_21", "Google Takeout", "noreply@google.com", "Your archive of Google data is ready to download", "The requested export archive will remain available for 7 days.", False, "auto", "others"),
        ("oth_22", "Electricity Meter", "support@smartgrid.in", "Smart Meter Installation Notice", "Technicians will visit your building between 11 AM and 2 PM.", False, "", "others"),
        ("oth_23", "Pest Control", "service@hicare.in", "Quarterly Home Treatment Scheduled", "Confirm if someone will be home on Saturday morning.", False, "", "others"),
        ("oth_24", "Photocopy & Print", "orders@printo.in", "Business Cards & Spiral Bound Prints Ready", "Collect your print order from our Koramangala counter.", False, "auto", "others"),
    ]

    samples: List[Dict[str, Any]] = []
    for idx, row in enumerate(raw_entries, start=1):
        group_id, sender, sender_email, subject, body, has_att, hdr_flag, labels = row
        headers = {}
        if hdr_flag == "auto":
            headers = {"auto-submitted": "auto-generated"}
        elif hdr_flag == "unsub":
            headers = {"list-unsubscribe": "<mailto:unsubscribe@example.com>"}
        samples.append(
            {
                "sample_id": f"sample_{idx:03d}",
                "group_id": group_id,
                "sender": sender,
                "sender_email": sender_email,
                "subject": subject,
                "body_text": body,
                "has_attachments": int(has_att),
                "raw_headers": headers,
                "labels": labels,
            }
        )
    return samples


def ensure_dataset_csv(path: Path = DATASET_PATH) -> Path:
    """Write curated multi-label dataset CSV if missing or regenerate cleanly."""
    path.parent.mkdir(parents=True, exist_ok=True)
    samples = _build_curated_samples()
    fieldnames = [
        "sample_id",
        "group_id",
        "sender",
        "sender_email",
        "subject",
        "body_text",
        "has_attachments",
        "raw_headers",
        "labels",
    ]
    import json

    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in samples:
            writer.writerow({**row, "raw_headers": json.dumps(row["raw_headers"])})
    return path


def load_dataset(path: Path = DATASET_PATH) -> List[Dict[str, Any]]:
    """Load dataset records from CSV."""
    import json

    if not path.exists():
        ensure_dataset_csv(path)
    records: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            records.append(
                {
                    "sample_id": row["sample_id"],
                    "group_id": row["group_id"],
                    "sender": row["sender"],
                    "sender_email": row["sender_email"],
                    "subject": row["subject"],
                    "body_text": row["body_text"],
                    "has_attachments": bool(int(row["has_attachments"])),
                    "raw_headers": json.loads(row["raw_headers"] or "{}"),
                    "labels": [lbl.strip() for lbl in row["labels"].split("|") if lbl.strip()],
                }
            )
    return records

