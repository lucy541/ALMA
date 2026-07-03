import { ChangeEventHandler } from "react";

type ResumeInputProps = {
  error?: string;
  resumeLabel: string;
  onChange: ChangeEventHandler<HTMLInputElement>;
};

export function ResumeInput({ error, resumeLabel, onChange }: ResumeInputProps) {
  return (
    <div>
      <label className="block text-sm font-medium text-ink" htmlFor="resume">
        Resume
      </label>
      <div className="mt-2 rounded-md border border-dashed border-slate-300 bg-slate-50 p-4">
        <input
          accept=".pdf,.doc,.docx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          aria-describedby={error ? "resume-error" : "resume-help"}
          aria-invalid={Boolean(error)}
          className="block w-full cursor-pointer text-sm text-slate-700 file:mr-4 file:rounded-md file:border-0 file:bg-ink file:px-4 file:py-2 file:text-sm file:font-semibold file:text-white hover:file:bg-slate-700"
          id="resume"
          name="resume"
          onChange={onChange}
          type="file"
        />
        <p className="mt-3 text-sm text-slate-600" id="resume-help">
          {resumeLabel}
        </p>
      </div>
      {error ? (
        <p className="mt-2 text-sm text-red-700" id="resume-error">
          {error}
        </p>
      ) : null}
    </div>
  );
}
