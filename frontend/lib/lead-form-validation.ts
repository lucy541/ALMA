const MAX_RESUME_BYTES = 5 * 1024 * 1024;
const ALLOWED_EXTENSIONS = [".pdf", ".doc", ".docx"] as const;
const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export type FormErrors = {
  firstName?: string;
  lastName?: string;
  email?: string;
  resume?: string;
  form?: string;
};

function fileExtension(file: File): string {
  const dot = file.name.lastIndexOf(".");
  return dot >= 0 ? file.name.slice(dot).toLowerCase() : "";
}

function isAllowedResume(file: File): boolean {
  return ALLOWED_EXTENSIONS.includes(
    fileExtension(file) as (typeof ALLOWED_EXTENSIONS)[number],
  );
}

export function validateLeadForm(values: {
  firstName: string;
  lastName: string;
  email: string;
  resume: File | null;
}): FormErrors {
  const errors: FormErrors = {};
  if (!values.firstName.trim()) {
    errors.firstName = "Enter your first name.";
  }
  if (!values.lastName.trim()) {
    errors.lastName = "Enter your last name.";
  }
  if (!EMAIL_RE.test(values.email.trim())) {
    errors.email = "Enter a valid email address.";
  }
  if (!values.resume) {
    errors.resume = "Upload your resume.";
  } else if (!isAllowedResume(values.resume)) {
    errors.resume = "Upload a PDF, DOC, or DOCX file.";
  } else if (values.resume.size > MAX_RESUME_BYTES) {
    errors.resume = "Resume must be 5 MB or smaller.";
  } else if (values.resume.size === 0) {
    errors.resume = "Resume file is empty.";
  }
  return errors;
}
