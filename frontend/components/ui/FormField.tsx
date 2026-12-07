export function FormField({
  label,
  htmlFor,
  error,
  children,
}: {
  label: string;
  htmlFor: string;
  error?: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <label htmlFor={htmlFor} className="block text-sm font-medium text-ivory-200">
        {label}
      </label>
      <div className="mt-1.5">{children}</div>
      {error && <p className="mt-1.5 text-sm text-red-400">{error}</p>}
    </div>
  );
}

export const inputClasses =
  "w-full rounded-sm border border-brass-400/30 bg-navy-800 px-3.5 py-2.5 text-ivory-100 placeholder:text-ivory-300/40 focus:border-saffron-500 focus:outline-none";
