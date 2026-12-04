"""User-facing messages and paging limits shared by every API."""

DEFAULT_EXCEPTION_MESSAGE = "An internal server error occurred. Please contact support if the issue persists"
INVALID_PAGE_MESSAGE = "Page and page size must be 1 or more"
PAGE_NOT_FOUND_MESSAGE = "That page does not exist"

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200

# Applications
DATE_APPLIED_FUTURE_MESSAGE = "Date applied cannot be in the future."
RESUME_NOT_FOUND_MESSAGE = "Resume not found."
CONTACT_NOT_FOUND_MESSAGE = "Contact not found."
APPLICATION_CREATED_MESSAGE = "Application added."
APPLICATION_UPDATED_MESSAGE = "Application updated."
APPLICATION_DELETED_MESSAGE = "Application deleted."
STATUS_CHANGED_MESSAGE = "Status updated."
STATUS_UNCHANGED_MESSAGE = "Status is already set to that value."
STATUS_CHANGE_UPDATED_MESSAGE = "Status change date updated."

# Companies
COMPANY_CREATED_MESSAGE = "Company added."
COMPANY_UPDATED_MESSAGE = "Company updated."
COMPANY_DELETED_MESSAGE = "Company deleted."
COMPANY_NAME_EXISTS_MESSAGE = "You already have a company with this name."
COMPANY_IN_USE_MESSAGE = "This company has applications, so it cannot be deleted."

# Application records
APPLICATION_NOT_FOUND_MESSAGE = "Application not found."
APPLICATION_ID_REQUIRED_MESSAGE = "This field is required."
CONTACT_CREATED_MESSAGE = "Contact added."
CONTACT_UPDATED_MESSAGE = "Contact updated."
CONTACT_DELETED_MESSAGE = "Contact deleted."
CONTACT_LINKED_MESSAGE = "Contact linked."
CONTACT_UNLINKED_MESSAGE = "Contact unlinked."
REMINDER_CREATED_MESSAGE = "Reminder added."
REMINDER_UPDATED_MESSAGE = "Reminder updated."
REMINDER_DELETED_MESSAGE = "Reminder deleted."
INTERVIEW_CREATED_MESSAGE = "Interview added."
INTERVIEW_UPDATED_MESSAGE = "Interview updated."
INTERVIEW_DELETED_MESSAGE = "Interview deleted."
OFFER_CREATED_MESSAGE = "Offer added."
OFFER_UPDATED_MESSAGE = "Offer updated."
OFFER_DELETED_MESSAGE = "Offer deleted."
OFFER_EXISTS_MESSAGE = "This application already has an offer."

# Hunt settings, resumes, search
HUNT_SETTINGS_UPDATED_MESSAGE = "Hunt settings saved."
RESUME_EXTENSION_MESSAGE = "Resume must be a .pdf, .doc or .docx file."
RESUME_CREATED_MESSAGE = "Resume uploaded."
RESUME_UPDATED_MESSAGE = "Resume updated."
RESUME_DELETED_MESSAGE = "Resume deleted."
RESUME_FILE_MISSING_MESSAGE = "Resume file is missing."

# Accounts, invites and admin
INVITE_ONLY_MESSAGE = "Access is by invitation. Ask the owner to invite this email."
INVITE_CREATED_MESSAGE = "Invite added and notice email sent."
INVITE_EMAIL_FAILED_MESSAGE = "Invite added, but the notice email could not be sent."
INVITE_EXISTS_MESSAGE = "This email is already invited."
INVITE_DELETED_MESSAGE = "Invite revoked."
INVITE_USED_MESSAGE = "This invite has been used. Deactivate the user instead."
INVITE_NOTICE_SUBJECT = "You are invited to Jobs Tracker"
USER_ACTIVATED_MESSAGE = "User reactivated."
USER_DEACTIVATED_MESSAGE = "User deactivated."
CANNOT_DEACTIVATE_SELF_MESSAGE = "You cannot deactivate your own account."
CONFIRM_EMAIL_MISMATCH_MESSAGE = "Type your own email address to confirm."
ACCOUNT_DELETED_MESSAGE = "Your account and all your data have been deleted."
