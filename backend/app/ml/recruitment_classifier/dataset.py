"""Curated group-tagged dataset covering all 14 recruitment intents for offline training/eval."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parents[4]
RECRUITMENT_DATASET_PATH = ROOT_DIR / "data" / "recruitment_intent_dataset.csv"

INTENT_HIERARCHY: Dict[str, Dict[str, str]] = {
    "job_opportunity_alert": {"family": "discovery", "stage": "Job Alert"},
    "recruiter_outreach": {"family": "discovery", "stage": "Recruiter Outreach"},
    "application_acknowledgement": {"family": "application", "stage": "Application Acknowledged"},
    "shortlisting_update": {"family": "application", "stage": "Shortlisted"},
    "assessment_invitation": {"family": "assessment", "stage": "Assessment Invited"},
    "technical_interview_invitation": {"family": "interview", "stage": "Technical Interview"},
    "hr_interview_invitation": {"family": "interview", "stage": "HR Interview"},
    "next_round_notification": {"family": "interview", "stage": "Next Round"},
    "interview_rescheduling": {"family": "interview_update", "stage": "Interview Rescheduled"},
    "interview_cancellation": {"family": "interview_update", "stage": "Interview Cancelled"},
    "rejection_email": {"family": "outcome", "stage": "Rejected"},
    "offer_letter": {"family": "outcome", "stage": "Offer Received"},
    "document_verification": {"family": "onboarding", "stage": "Document Verification"},
    "onboarding_instructions": {"family": "onboarding", "stage": "Onboarding"},
}


def _build_samples() -> List[Dict[str, Any]]:
    raw = [
        # 1. job_opportunity_alert (10)
        ("ja_01", "LinkedIn Jobs", "jobs-noreply@linkedin.com", "25 new Python Backend jobs in Bengaluru", "Recommended jobs based on your profile: Backend Engineer at Cred, Python Developer at Zoho.", "job_opportunity_alert"),
        ("ja_02", "Wellfound", "digest@wellfound.com", "Top remote startup engineering roles this week", "Check out 14 matching Full Stack Python openings with salary bands listed.", "job_opportunity_alert"),
        ("ja_03", "Naukri Job Alerts", "alerts@naukri.com", "Job Alert: Machine Learning Engineer openings in Pune", "We found 12 new jobs matching your search alert for ML Engineer.", "job_opportunity_alert"),
        ("ja_04", "Indeed Alerts", "alert@indeed.com", "New jobs for Software Engineer I near Mumbai", "Daily job digest: 18 newly posted backend and data engineering jobs.", "job_opportunity_alert"),
        ("ja_05", "Glassdoor", "noreply@glassdoor.com", "Companies hiring FastAPI developers right now", "Explore 9 new listings matching your saved job alert.", "job_opportunity_alert"),
        ("ja_06", "Internshala", "alerts@internshala.com", "New Machine Learning Internships posted today", "Apply to curated summer remote internships before deadlines close.", "job_opportunity_alert"),
        ("ja_07", "Instahyre", "notifications@instahyre.com", "5 curated backend roles match your preferences", "Review these newly opened software engineering opportunities.", "job_opportunity_alert"),
        ("ja_08", "Remotive Digest", "digest@remotive.com", "Weekly remote Python & AI job roundup", "Hand-picked remote software developer positions hiring globally.", "job_opportunity_alert"),
        ("ja_09", "Unstop", "no-reply@unstop.com", "Hiring drives open for 2026 graduates", "Register for upcoming software engineering hiring challenges.", "job_opportunity_alert"),
        ("ja_10", "Hirist Tech", "alerts@hirist.com", "Trending Python & Cloud openings this week", "Browse fresh tech roles posted by verified engineering teams.", "job_opportunity_alert"),

        # 2. recruiter_outreach (10)
        ("ro_01", "Priya Nair", "priya.nair@talentbridge.io", "Python FastAPI opportunity at Series B FinTech", "Hi, came across your GitHub and resume. Are you open to exploring a Backend Engineer role in Bengaluru?", "recruiter_outreach"),
        ("ro_02", "Arjun Mehta (Recruiting)", "arjun@stripe.com", "Reaching out from Stripe Engineering Recruiting", "Your distributed systems background caught our eye. Would you be interested in chatting about our Backend role?", "recruiter_outreach"),
        ("ro_03", "Riya Kapoor", "riya@apexstaffing.in", "Urgent opening: Applied ML Engineer (Remote)", "Hi, we have an immediate opening with our client. Please share your updated CV and notice period if interested.", "recruiter_outreach"),
        ("ro_04", "Mark Chen", "mchen@datascale.ai", "Are you open to a new Full-Stack Python role?", "I lead talent at DataScale and wanted to see if you are exploring new opportunities this quarter.", "recruiter_outreach"),
        ("ro_05", "Sneha Joshi", "sneha.j@razorpay.com", "Potential fit on Razorpay Payments Platform team", "Hi there, would love to connect for a quick exploratory chat about our SDE-1 backend openings.", "recruiter_outreach"),
        ("ro_06", "Karan Malhotra", "karan@cloudnative.dev", "Direct outreach: Platform Engineer role", "Saw your work with Docker and PostgreSQL. Let me know if you want to learn about our team.", "recruiter_outreach"),
        ("ro_07", "Divya Menon", "divya@korshire.com", "Exciting Python & NLP role in Hyderabad", "Hello, are you currently open to switching? Happy to share the JD if you reply with your availability.", "recruiter_outreach"),
        ("ro_08", "Samir Verma", "samir@startupx.io", "Founding Engineer role - quick intro?", "I am the CTO at StartupX and liked your resume. Free for a brief coffee chat this week?", "recruiter_outreach"),
        ("ro_09", "Nisha Sharma", "nisha@techrecruiters.in", "Hiring for Data Engineer - Infosys Finacle", "Please let me know your current CTC, expected CTC, and notice period to process your profile.", "recruiter_outreach"),
        ("ro_10", "Alex Rivera", "arivera@devtools.co", "Touching base regarding Backend Python opportunity", "Hi, reaching out directly regarding a remote engineering role on our API team.", "recruiter_outreach"),

        # 3. application_acknowledgement (10)
        ("aa_01", "Razorpay Careers", "careers@razorpay.com", "Application Received - Backend Software Engineer (RZP-4412)", "Thank you for applying to Razorpay! We have received your application and our team will review it shortly.", "application_acknowledgement"),
        ("aa_02", "Greenhouse", "no-reply@greenhouse.io", "Thank you for applying to Acme Corp", "Your application for Software Engineer has been successfully submitted (Reference #GH-99201).", "application_acknowledgement"),
        ("aa_03", "Workday", "myworkday@atlassian.com", "We received your application for Backend Developer", "Thanks for your interest in Atlassian. Your application Req ID JR-8821 is currently in review.", "application_acknowledgement"),
        ("aa_04", "Lever Hire", "no-reply@hire.lever.co", "Confirmation of your application at FinFlow", "This is to confirm we received your resume for the ML Engineer position.", "application_acknowledgement"),
        ("aa_05", "Ashby Recruiting", "noreply@ashbyhq.com", "Application acknowledgement: AI Platform Engineer", "Thank you for submitting your application. If your skills match our needs, a recruiter will contact you.", "application_acknowledgement"),
        ("aa_06", "SmartRecruiters", "notifications@smartrecruiters.com", "Application Submitted - Data Engineer", "We appreciate your interest in CloudScale. Your candidate profile has been logged.", "application_acknowledgement"),
        ("aa_07", "Zoho Recruit", "careers@saascorp.com", "Thanks for applying to Junior Python Developer", "Your application reference APP-77412 has been received by our hiring team.", "application_acknowledgement"),
        ("aa_08", "Indeed Apply", "indeedapply@indeed.com", "You applied to Software Developer at RetailIQ", "Your application was sent to RetailIQ. Keep an eye on your inbox for updates.", "application_acknowledgement"),
        ("aa_09", "Swiggy Talent", "talent@swiggy.in", "We've received your application (Job ID: SWG-310)", "Thank you for applying to Swiggy! Our recruiters review applications on a rolling basis.", "application_acknowledgement"),
        ("aa_10", "Oracle Recruiting", "recruiting@oracle.com", "Submission Confirmed: Member of Technical Staff", "Thank you for applying to Job ID 240981. You can check status anytime on the candidate portal.", "application_acknowledgement"),

        # 4. shortlisting_update (10)
        ("su_01", "Talent Team", "careers@fintechlabs.in", "Congratulations! Your profile has been shortlisted", "We reviewed your application for Backend Engineer and are pleased to inform you that you are shortlisted for next steps.", "shortlisting_update"),
        ("su_02", "Campus Placement Cell", "placements@college.edu", "Shortlisted candidates for TCS Digital drive", "Your resume has been shortlisted by TCS. Watch for interview slot announcements shortly.", "shortlisting_update"),
        ("su_03", "Internshala", "alerts@internshala.com", "Application Shortlisted: Machine Learning Intern", "The employer at AI Labs has shortlisted your application and moved you to screening.", "shortlisting_update"),
        ("su_04", "Workday", "careers@adobe.com", "Status Update: Shortlisted for Hiring Manager Review", "Good news! Your profile passed initial screening for Software Engineer I and is shortlisted.", "shortlisting_update"),
        ("su_05", "Naukri", "updates@naukri.com", "Your application was shortlisted by CloudNine Tech", "Recruiter marked your profile as shortlisted for Python Developer.", "shortlisting_update"),
        ("su_06", "HR Team", "hr@cred.club", "Profile Shortlisted - Backend Platform", "Our engineering lead reviewed your portfolio and shortlisted your candidacy.", "shortlisting_update"),
        ("su_07", "Unstop", "no-reply@unstop.com", "Shortlist Update: Qualified for Hiring Challenge Phase 2", "Congratulations on making the shortlist out of 5,000 applicants.", "shortlisting_update"),
        ("su_08", "Freshworks Talent", "careers@freshworks.com", "Great news regarding your Software Engineer application", "You have been shortlisted for the upcoming interview process. Scheduling details will follow.", "shortlisting_update"),
        ("su_09", "Keka Hire", "talent@groww.in", "Update: Application Shortlisted", "Your application for Data Analyst has cleared resume screening.", "shortlisting_update"),
        ("su_10", "Talent Acquisition", "recruiting@postman.com", "Shortlisted for Backend Engineer opening", "Our team liked your experience and shortlisted your profile for our hiring pipeline.", "shortlisting_update"),

        # 5. assessment_invitation (10)
        ("as_01", "HackerRank", "noreply@hackerrank.com", "Invitation: Python & SQL Coding Assessment - FinTech Corp", "Complete your 90-minute coding test at https://www.hackerrank.com/tests/abc123 before Dec 12, 2026 11:59 PM IST.", "assessment_invitation"),
        ("as_02", "Codility", "support@codility.com", "Online Coding Assessment Link - Backend Role", "You are invited to take our Codility challenge via https://app.codility.com/test/xyz99 within 72 hours.", "assessment_invitation"),
        ("as_03", "Mettl Assessments", "assessments@mettl.com", "Proctored Technical Test Invitation - FinServe", "Launch your online aptitude and coding assessment before Friday 6:00 PM IST.", "assessment_invitation"),
        ("as_04", "CodeSignal", "no-reply@codesignal.com", "General Coding Assessment Request from Stripe", "Please complete your CodeSignal assessment using link https://app.codesignal.com/assess/12345 by Monday.", "assessment_invitation"),
        ("as_05", "Hiring Team", "careers@startupai.com", "Take-Home Technical Assignment - ML Engineer", "Please build the FastAPI classification service described in the attached prompt and submit before Dec 15.", "assessment_invitation"),
        ("as_06", "TestGorilla", "noreply@testgorilla.com", "You've been invited to an online skills assessment", "Complete the Python and problem-solving evaluation within 3 days.", "assessment_invitation"),
        ("as_07", "HackerEarth", "assessments@hackerearth.com", "Online Coding Test Invitation - Data Engineer", "Your test link is active until Sunday 11:59 PM UTC.", "assessment_invitation"),
        ("as_08", "Mercer Mettl", "no-reply@mercer.com", "Reminder: Complete your technical coding test", "Your assessment deadline is tomorrow at 5:00 PM IST.", "assessment_invitation"),
        ("as_09", "Karate / Qualified", "noreply@qualified.io", "Backend Python Assessment Invitation", "Start your timed coding assessment using your personal link before it expires.", "assessment_invitation"),
        ("as_10", "Engineering Hiring", "hiring@devtools.io", "Take-home coding project instructions", "Submit your GitHub repository link before Dec 18, 2026.", "assessment_invitation"),

        # 6. technical_interview_invitation (10)
        ("ti_01", "Anjali Deshmukh", "anjali@techcorp.io", "Technical Interview Round 1 - Backend Engineer", "We would like to invite you to Technical Interview Round 1 on Dec 10, 2026 at 3:00 PM IST via https://meet.google.com/abc-defg-hij.", "technical_interview_invitation"),
        ("ti_02", "Goldman Sachs Recruiting", "gs-careers@gs.com", "CoderPad Live Coding Interview Invitation", "Join our engineering panel for a 60-minute technical coding interview on Thursday at 11:00 AM IST.", "technical_interview_invitation"),
        ("ti_03", "Atlassian Talent", "recruiting@atlassian.com", "System Design & Architecture Interview Invite", "Your technical system design round is scheduled via Zoom https://zoom.us/j/9988776655 on Friday at 4:30 PM IST.", "technical_interview_invitation"),
        ("ti_04", "Tech Mahindra", "talent@techmahindra.com", "L1 Technical Discussion - Python & PostgreSQL", "Please join the MS Teams technical interview tomorrow at 2:00 PM IST.", "technical_interview_invitation"),
        ("ti_05", "Razorpay Hiring", "interviews@razorpay.com", "DSA & Problem Solving Interview Invitation", "Confirmed for Monday 10:30 AM IST. Meeting link: https://meet.google.com/rzp-live-123.", "technical_interview_invitation"),
        ("ti_06", "CloudScale Engineering", "talent@cloudscale.com", "Technical Deep-Dive Interview with Staff Engineer", "Let's discuss your backend architecture projects during this 45-minute technical interview.", "technical_interview_invitation"),
        ("ti_07", "Swiggy Careers", "interviews@swiggy.in", "Machine Coding Round Invitation - SDE-1", "Please join the live machine coding technical interview on Dec 14 at 11:00 AM IST.", "technical_interview_invitation"),
        ("ti_08", "Flipkart Talent", "careers@flipkart.com", "Technical Interview Slot Confirmation", "Your technical interview with the Backend Lead is confirmed via Google Meet.", "technical_interview_invitation"),
        ("ti_09", "Zoho Engineering", "hr@zoho.com", "Round 2 Programming & SQL Interview", "Invited for technical programming round at our campus / virtual link tomorrow 10 AM.", "technical_interview_invitation"),
        ("ti_10", "AI Labs", "hiring@ailabs.ai", "ML & NLP Technical Interview Invitation", "Discuss model evaluation and Python pipelines with our ML Lead on Wednesday at 5:00 PM UTC.", "technical_interview_invitation"),

        # 7. hr_interview_invitation (10)
        ("hi_01", "Meera Nair (HR)", "meera.hr@stripe.com", "HR Screening Call Invitation - Backend Engineer", "Hi, I would love to schedule a 25-minute introductory HR call to discuss your background, compensation expectations, and notice period.", "hr_interview_invitation"),
        ("hi_02", "Keka Hire", "hr@fintechlabs.in", "HR & Culture Fit Discussion Invitation", "Congratulations on clearing the technical round! Let's schedule your HR interview tomorrow at 12:00 PM IST.", "hr_interview_invitation"),
        ("hi_03", "People Ops", "people@startupx.io", "Introductory Recruiter Phone Screen", "Please share your availability for a 20-minute HR phone screen this week.", "hr_interview_invitation"),
        ("hi_04", "Freshworks HR", "hr-team@freshworks.com", "HR Discussion & Behavioral Round Invite", "Join our HR Partner via Zoom https://zoom.us/j/1122334455 on Friday at 3:30 PM IST.", "hr_interview_invitation"),
        ("hi_05", "Infosys Talent", "hr@infosys.com", "HR Interview Schedule - Systems Engineer", "You are invited for the final HR interview round on Monday at 11:00 AM IST.", "hr_interview_invitation"),
        ("hi_06", "Bamboohr", "notifications@bamboohr.com", "Culture & Values HR Call Scheduled", "Your 30-minute HR conversation with People Operations is confirmed for Thursday.", "hr_interview_invitation"),
        ("hi_07", "Cred People Team", "people@cred.club", "HR Alignment & Compensation Discussion", "Let's connect for an HR round regarding role expectations and timeline.", "hr_interview_invitation"),
        ("hi_08", "Zomato Talent", "hr@zomato.com", "Recruiter Screening Call Invitation", "Book a 15-minute HR intro call slot using our calendar link.", "hr_interview_invitation"),
        ("hi_09", "Wipro HR", "careers@wipro.com", "HR Round Virtual Interview Link", "Join the HR interview panel on Tuesday at 4:00 PM IST.", "hr_interview_invitation"),
        ("hi_10", "BrowserStack HR", "talent@browserstack.com", "People Team Behavioral Interview Invite", "We would like to invite you to an HR behavioral discussion this Wednesday.", "hr_interview_invitation"),

        # 8. next_round_notification (10)
        ("nr_01", "Greenhouse", "no-reply@greenhouse.io", "Congratulations! Moving forward to Next Round", "Great job in Round 1! We are advancing you to the next round with the Engineering Manager.", "next_round_notification"),
        ("nr_02", "Lever Hire", "no-reply@hire.lever.co", "Next Steps: Final Panel Round", "The technical team enjoyed speaking with you and would like to move forward to the final panel round.", "next_round_notification"),
        ("nr_03", "Talent Team", "careers@razorpay.com", "Advancing to Round 3 - Bar Raiser", "You cleared Round 2! Please share your availability for the next interview round.", "next_round_notification"),
        ("nr_04", "Ashish Verma", "ashish@startupx.ai", "Feedback & Next Round with Founders", "Positive feedback from our engineers! Let's proceed to the next round with our co-founders.", "next_round_notification"),
        ("nr_05", "Workday", "careers@salesforce.com", "Update: Progressed to Next Interview Stage", "Your candidacy has progressed to the next stage of interviews.", "next_round_notification"),
        ("nr_06", "Swiggy Hiring", "talent@swiggy.in", "You cleared Technical Round 1 - Next Round Info", "Happy to share that you cleared Round 1 and are invited to Round 2 next week.", "next_round_notification"),
        ("nr_07", "SmartRecruiters", "notifications@smartrecruiters.com", "Next-round notification: Architecture Round", "You have been advanced to the next round of the selection process.", "next_round_notification"),
        ("nr_08", "Postman Recruiting", "recruiting@postman.com", "Moving to Final Leadership Round", "Congratulations on passing the coding round; we are scheduling the next round shortly.", "next_round_notification"),
        ("nr_09", "Atlassian Talent", "talent@atlassian.com", "Next Round Notification - Values & Craft", "We are excited to advance you to our next interview stage.", "next_round_notification"),
        ("nr_10", "Deel Hiring", "talent@deel.com", "Advancing to Phase 3 Interview", "Great news! The hiring manager wants to advance you to the next round.", "next_round_notification"),

        # 9. interview_rescheduling (10)
        ("ir_01", "Lever Hire", "no-reply@hire.lever.co", "Interview Rescheduled - Full Stack Engineer", "Due to panel unavailability, your interview has been rescheduled to Thursday Dec 17, 2026 at 11:30 AM IST.", "interview_rescheduling"),
        ("ir_02", "Anjali Deshmukh", "anjali@techcorp.io", "Updated Time: Technical Interview Rescheduled", "Apologies for the inconvenience. We need to reschedule tomorrow's interview to Friday at 4:00 PM IST.", "interview_rescheduling"),
        ("ir_03", "Greenhouse", "no-reply@greenhouse.io", "Reschedule Notification for Your Upcoming Interview", "Your interview originally set for Tuesday has been moved to Wednesday at 2:30 PM UTC. New link: https://meet.google.com/new-time-111.", "interview_rescheduling"),
        ("ir_04", "Razorpay Talent", "interviews@razorpay.com", "Change in Interview Timing - Backend Engineer", "Please note your interview slot has been rescheduled to 5:00 PM IST tomorrow.", "interview_rescheduling"),
        ("ir_05", "HR Operations", "hr@cloudscale.com", "Rescheduling your HR discussion", "Could we push today's HR call by 1 hour to 3:00 PM IST? Updated calendar invite sent.", "interview_rescheduling"),
        ("ir_06", "Workday", "myworkday@oracle.com", "Updated Interview Schedule", "Your technical interview date has been revised to Dec 21, 2026 at 10:00 AM IST.", "interview_rescheduling"),
        ("ir_07", "Zoom Scheduling", "talent@finflow.io", "Postponed & Rescheduled: System Design Round", "Our interviewer had an urgent conflict; your round is rescheduled to next Monday.", "interview_rescheduling"),
        ("ir_08", "Freshworks", "careers@freshworks.com", "Re: Technical Interview Round 2 - New Slot", "Confirming the rescheduled interview time for Thursday 11:00 AM IST.", "interview_rescheduling"),
        ("ir_09", "Swiggy", "interviews@swiggy.in", "Interview Time Change Confirmation", "Your interview has been shifted to 4:30 PM IST on Dec 15.", "interview_rescheduling"),
        ("ir_10", "TechCorp HR", "hr@techcorp.io", "Rescheduled Interview Invite", "Updated invite attached with new date and Zoom URL.", "interview_rescheduling"),

        # 10. interview_cancellation (10)
        ("ic_01", "iCIMS Talent", "talent@enterprise.com", "Interview Cancelled - Position Placed on Hold", "We regret to inform you that tomorrow's scheduled interview has been cancelled as the role is temporarily on hold.", "interview_cancellation"),
        ("ic_02", "Greenhouse", "no-reply@greenhouse.io", "Cancellation Notice: Backend Engineer Interview", "Your scheduled interview for Friday has been cancelled because the position has been filled.", "interview_cancellation"),
        ("ic_03", "Recruiting Team", "careers@startupz.io", "Cancelling upcoming interview", "Unfortunately we must cancel our upcoming interview scheduled for Dec 12 due to budget freeze.", "interview_cancellation"),
        ("ic_04", "Workday", "myworkday@globalcorp.com", "Interview Event Cancelled", "This calendar event has been cancelled by the hiring team.", "interview_cancellation"),
        ("ic_05", "Talent Ops", "talent@retailiq.com", "Update: Today's interview is cancelled", "Please do not join the meeting link today; the interview has been cancelled.", "interview_cancellation"),
        ("ic_06", "Lever", "no-reply@hire.lever.co", "Interview Cancellation Confirmation", "As requested, we have cancelled your upcoming interview slot.", "interview_cancellation"),
        ("ic_07", "HR Desk", "hr@fintech.co", "Notice: Interview Cancelled due to role closure", "We are cancelling the panel interview as internal headcount was closed.", "interview_cancellation"),
        ("ic_08", "Ashby", "noreply@ashbyhq.com", "Cancelled: Technical Screen", "Your technical screen appointment has been cancelled.", "interview_cancellation"),
        ("ic_09", "SmartRecruiters", "notifications@smartrecruiters.com", "Interview Cancelled - Req #401", "The scheduled hiring manager call has been cancelled.", "interview_cancellation"),
        ("ic_10", "Talent Acquisition", "recruiting@acmecorp.com", "Interview Cancellation Notice", "Sorry to share that the interview is cancelled as hiring priorities shifted.", "interview_cancellation"),

        # 11. rejection_email (10)
        ("rj_01", "Greenhouse", "no-reply@greenhouse.io", "Update on your application for ML Engineer", "Thank you for interviewing with us. Unfortunately, we have decided to move forward with other candidates for this role.", "rejection_email"),
        ("rj_02", "Oracle Recruiting", "recruiting@oracle.com", "Regret: Application Not Selected (Job ID 240981)", "After careful review, we will not be progressing your application further at this time.", "rejection_email"),
        ("rj_03", "Atlassian Talent", "careers@atlassian.com", "Your application to Software Engineer", "While your background is impressive, we are unable to offer you a position for this opening.", "rejection_email"),
        ("rj_04", "Stripe Recruiting", "no-reply@stripe.com", "Following up on your Stripe application", "Thank you for your time. Regrettably, we will not be advancing your candidacy to the next stage.", "rejection_email"),
        ("rj_05", "Lever Hire", "no-reply@hire.lever.co", "Update regarding Backend Developer role", "We appreciate your interest, however we have chosen another candidate whose skills more closely align.", "rejection_email"),
        ("rj_06", "Workday", "careers@amazon.jobs", "Application Status: No Longer Under Consideration", "We regret to inform you that your application was not selected for this role.", "rejection_email"),
        ("rj_07", "Swiggy Careers", "talent@swiggy.in", "Thank you for interviewing with Swiggy", "Unfortunately, based on interview feedback, we will not be moving forward at this stage.", "rejection_email"),
        ("rj_08", "Razorpay Talent", "careers@razorpay.com", "Outcome of your Backend Engineer application", "We appreciate the effort you put into the process, but cannot move forward right now.", "rejection_email"),
        ("rj_09", "SmartRecruiters", "notifications@smartrecruiters.com", "Application Outcome Notice", "After reviewing your assessment, we will not be proceeding with your application.", "rejection_email"),
        ("rj_10", "Freshworks", "careers@freshworks.com", "Update on your Software Engineer candidacy", "Unfortunately we won't be moving forward with your candidacy at this time.", "rejection_email"),

        # 12. offer_letter (10)
        ("of_01", "Swiggy Careers", "talent@swiggy.in", "Congratulations! Offer of Employment - Data Engineer", "We are delighted to extend an official offer letter for the Data Engineer position. Please sign and accept by Dec 20.", "offer_letter"),
        ("of_02", "Razorpay HR", "offers@razorpay.com", "Official Job Offer Letter - Backend Software Engineer", "Congratulations! Attached is your formal offer of employment including CTC and joining bonus details.", "offer_letter"),
        ("of_03", "DocuSign / Deel", "contracts@deel.com", "Offer Agreement Ready for E-Signature", "Your formal employment offer letter for Senior Python Developer is ready for signature.", "offer_letter"),
        ("of_04", "Atlassian People", "offers@atlassian.com", "Welcome to Atlassian! Your Offer Package", "We are thrilled to extend a formal job offer for SDE-1. Review compensation and equity terms.", "offer_letter"),
        ("of_05", "StartupX Founders", "founders@startupx.ai", "Formal Offer Letter - Founding ML Engineer", "We loved meeting you and are excited to send your formal offer letter!", "offer_letter"),
        ("of_06", "TCS Talent", "offers@tcs.com", "TCS Offer Letter & Joining Compensation", "Congratulations on your selection! Download your official offer letter from the portal.", "offer_letter"),
        ("of_07", "Zoho HR", "hr@zoho.com", "Offer of Appointment - Software Developer", "Pleased to offer you full-time employment as Software Developer starting January.", "offer_letter"),
        ("of_08", "Cred Talent", "offers@cred.club", "Congratulations on your Offer from CRED!", "Attached is your compensation breakdown and formal employment offer.", "offer_letter"),
        ("of_09", "Infosys HR", "offer@infosys.com", "Release of Official Offer Letter", "Accept your employment offer within 5 business days using the candidate portal.", "offer_letter"),
        ("of_10", "FinFlow HR", "hr@finflow.io", "Job Offer Confirmation - Python Engineer", "We are excited to extend a full-time offer to join our engineering team.", "offer_letter"),

        # 13. document_verification (10)
        ("dv_01", "HR Operations", "hr-onboarding@cloudscale.com", "Document Verification & Background Check Required", "Please upload your PAN card, Aadhaar, degree certificate, and previous payslips for background verification.", "document_verification"),
        ("dv_02", "SpringVerify", "verify@springverify.com", "Action Required: Complete Background Verification (BGV)", "Submit your employment verification documents and academic transcripts within 48 hours.", "document_verification"),
        ("dv_03", "AuthBridge", "bgv@authbridge.com", "Pre-Employment Document Verification Portal", "Upload your relieving letter and mark sheets to complete pre-joining verification.", "document_verification"),
        ("dv_04", "HireRight", "support@hireright.com", "Background Check Consent & ID Upload", "Complete your background screening form and upload government ID proof.", "document_verification"),
        ("dv_05", "TCS Onboarding", "bgv@tcs.com", "Pending Documents for BGV Clearance", "Your passport copy and provisional degree certificate are pending verification.", "document_verification"),
        ("dv_06", "Razorpay People", "bgv@razorpay.com", "Submit KYC & Academic Verification Docs", "Please upload scanned copies of your 10th, 12th, and B.Tech certificates.", "document_verification"),
        ("dv_07", "KPMG / FirstAdvantage", "screening@fadv.com", "Reference & Employment History Verification", "Confirm past employer HR contacts and upload experience letters.", "document_verification"),
        ("dv_08", "Bamboohr", "hr@acmecorp.com", "Pre-boarding Document Upload Reminder", "Upload signed NDA, bank cancelled cheque, and tax PAN details.", "document_verification"),
        ("dv_09", "Infosys BGV", "verification@infosys.com", "NSR & Document Verification Action", "Complete your National Skills Registry and document verification checklist.", "document_verification"),
        ("dv_10", "Compliance Team", "compliance@finflow.io", "Mandatory KYC & Background Check", "Upload identity proof before your joining date.", "document_verification"),

        # 14. onboarding_instructions (10)
        ("ob_01", "Rippling Onboarding", "onboarding@rippling.com", "Welcome! Complete Your Day 1 Onboarding Instructions", "Your start date is Jan 5. Complete laptop shipping address, Slack setup, and orientation schedule.", "onboarding_instructions"),
        ("ob_02", "IT & Workplace", "onboarding@razorpay.com", "Day 1 Joining Instructions & Laptop Pickup", "Report to Bengaluru HQ at 9:30 AM for badge issuance, orientation, and MacBook setup.", "onboarding_instructions"),
        ("ob_03", "People Operations", "people@cloudscale.com", "Your First Week Onboarding Schedule & Buddy", "Meet your onboarding buddy and attend the Engineering Bootcamp session on Monday.", "onboarding_instructions"),
        ("ob_04", "Workday Onboarding", "onboarding@atlassian.com", "Action Required: Pre-Start Onboarding Tasks", "Set up your corporate email credentials, payroll bank details, and benefits enrollment.", "onboarding_instructions"),
        ("ob_05", "HR Welcome Desk", "welcome@swiggy.in", "Joining Formalities & Induction Session Link", "Join the virtual new-hire induction Zoom session at 10:00 AM on your joining date.", "onboarding_instructions"),
        ("ob_06", "Deel Onboarding", "onboarding@deel.com", "Complete Payroll & Workspace Setup Before Day 1", "Follow the onboarding checklist to activate your company accounts.", "onboarding_instructions"),
        ("ob_07", "Freshworks People", "onboarding@freshworks.com", "Day 1 Orientation & Welcome Kit Tracking", "Your welcome kit has shipped! Here is your Day 1 agenda and IT setup guide.", "onboarding_instructions"),
        ("ob_08", "TCS iBegin", "joining@tcs.com", "Joining Letter & Induction Instructions", "Review reporting location, dress code, and Day 1 induction schedule.", "onboarding_instructions"),
        ("ob_09", "Engineering Ops", "eng-ops@startupx.ai", "First Day GitHub, AWS & Dev Environment Guide", "Follow the onboarding checklist to gain repository access on your start date.", "onboarding_instructions"),
        ("ob_10", "HR Onboarding", "hr@finflow.io", "Welcome Aboard! New Hire Orientation Details", "See attached Day 1 welcome agenda and payroll enrollment steps.", "onboarding_instructions"),
    ]

    samples: List[Dict[str, Any]] = []
    for idx, (gid, sender, semail, subj, body, intent) in enumerate(raw, start=1):
        samples.append(
            {
                "sample_id": f"rec_{idx:03d}",
                "group_id": gid,
                "sender": sender,
                "sender_email": semail,
                "subject": subj,
                "body_text": body,
                "intent": intent,
                "family": INTENT_HIERARCHY[intent]["family"],
            }
        )
    return samples


def ensure_recruitment_dataset_csv(path: Path = RECRUITMENT_DATASET_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = _build_samples()
    fieldnames = ["sample_id", "group_id", "sender", "sender_email", "subject", "body_text", "intent", "family"]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def load_recruitment_dataset(path: Path = RECRUITMENT_DATASET_PATH) -> List[Dict[str, Any]]:
    if not path.exists():
        ensure_recruitment_dataset_csv(path)
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

