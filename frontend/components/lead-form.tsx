"use client";

import { ChangeEvent, FormEvent, useMemo, useState } from "react";

import { LeadFormStatus } from "@/components/lead-form-status";
import { ResumeInput } from "@/components/resume-input";
import { TextInput } from "@/components/text-input";
import { ApiError, Lead, createLead } from "@/lib/api";
import { FormErrors, validateLeadForm } from "@/lib/lead-form-validation";

export function LeadForm() {
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [resume, setResume] = useState<File | null>(null);
  const [errors, setErrors] = useState<FormErrors>({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [createdLead, setCreatedLead] = useState<Lead | null>(null);

  const resumeLabel = useMemo(() => {
    if (!resume) {
      return "PDF, DOC, or DOCX up to 5 MB";
    }
    return `${resume.name} (${Math.ceil(resume.size / 1024)} KB)`;
  }, [resume]);

  function onResumeChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    setResume(file);
    setErrors((current) => ({ ...current, resume: undefined, form: undefined }));
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isSubmitting) {
      return;
    }

    const nextErrors = validateLeadForm({ firstName, lastName, email, resume });
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0 || !resume) {
      return;
    }

    setIsSubmitting(true);
    setCreatedLead(null);
    // Capture before the await: React nulls event.currentTarget once the
    // synchronous dispatch ends, so reading it after `await` throws.
    const formElement = event.currentTarget;
    try {
      const lead = await createLead({
        firstName: firstName.trim(),
        lastName: lastName.trim(),
        email: email.trim(),
        resume,
      });
      setCreatedLead(lead);
      setFirstName("");
      setLastName("");
      setEmail("");
      setResume(null);
      formElement.reset();
    } catch (error) {
      const message =
        error instanceof ApiError
          ? error.message
          : "The form could not be submitted. Please try again.";
      setErrors({ form: message });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="w-full rounded-lg border border-line bg-white p-5 shadow-panel sm:p-7">
      <div className="mb-6 border-b border-line pb-5">
        <h2 className="text-2xl font-semibold text-ink">Submit your inquiry</h2>
        <p className="mt-2 text-sm leading-6 text-slate-600">
          All fields are required. We only accept resume files in PDF, DOC, or DOCX format.
        </p>
      </div>

      <LeadFormStatus createdLead={createdLead} formError={errors.form} />

      <form className="space-y-5" onSubmit={onSubmit} noValidate>
        <div className="grid gap-4 sm:grid-cols-2">
          <TextInput
            error={errors.firstName}
            id="first-name"
            label="First name"
            name="firstName"
            onChange={(event) => setFirstName(event.target.value)}
            value={firstName}
          />
          <TextInput
            error={errors.lastName}
            id="last-name"
            label="Last name"
            name="lastName"
            onChange={(event) => setLastName(event.target.value)}
            value={lastName}
          />
        </div>

        <TextInput
          error={errors.email}
          id="email"
          inputMode="email"
          label="Email"
          name="email"
          onChange={(event) => setEmail(event.target.value)}
          type="email"
          value={email}
        />

        <ResumeInput error={errors.resume} onChange={onResumeChange} resumeLabel={resumeLabel} />

        <button
          className="inline-flex min-h-11 w-full items-center justify-center rounded-md bg-ink px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-700 disabled:cursor-not-allowed disabled:bg-slate-400 sm:w-auto"
          disabled={isSubmitting}
          type="submit"
        >
          {isSubmitting ? "Submitting..." : "Submit inquiry"}
        </button>
      </form>
    </section>
  );
}
