import { ChangeEventHandler, HTMLInputTypeAttribute } from "react";

type TextInputProps = {
  id: string;
  label: string;
  name: string;
  value: string;
  error?: string;
  type?: HTMLInputTypeAttribute;
  inputMode?: "email";
  onChange: ChangeEventHandler<HTMLInputElement>;
};

export function TextInput({
  id,
  label,
  name,
  value,
  error,
  type = "text",
  inputMode,
  onChange,
}: TextInputProps) {
  const errorId = `${id}-error`;
  return (
    <div>
      <label className="block text-sm font-medium text-ink" htmlFor={id}>
        {label}
      </label>
      <input
        aria-describedby={error ? errorId : undefined}
        aria-invalid={Boolean(error)}
        className="mt-2 w-full rounded-md border border-line px-3 py-2.5 text-ink outline-none transition focus:border-sage focus:ring-2 focus:ring-sage/20"
        id={id}
        inputMode={inputMode}
        name={name}
        onChange={onChange}
        type={type}
        value={value}
      />
      {error ? (
        <p className="mt-2 text-sm text-red-700" id={errorId}>
          {error}
        </p>
      ) : null}
    </div>
  );
}
