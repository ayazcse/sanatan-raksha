import { ButtonHTMLAttributes, forwardRef } from "react";
import Link from "next/link";
import clsx from "clsx";

type Variant = "primary" | "secondary" | "ghost";
type Size = "md" | "lg";

interface BaseProps {
  variant?: Variant;
  size?: Size;
  className?: string;
}

const variantClasses: Record<Variant, string> = {
  primary:
    "bg-saffron-500 text-ivory-100 hover:bg-saffron-600 active:bg-saffron-700 shadow-[0_1px_0_0_rgba(0,0,0,0.15)]",
  secondary:
    "bg-transparent text-ivory border border-brass-400/50 hover:border-brass-400 hover:bg-brass-400/10",
  ghost: "bg-transparent text-ivory-200 hover:bg-ivory-100/5",
};

const sizeClasses: Record<Size, string> = {
  md: "px-5 py-2.5 text-[0.95rem]",
  lg: "px-7 py-3.5 text-base",
};

const base =
  "inline-flex items-center justify-center gap-2 rounded-sm font-medium tracking-[0.01em] transition-colors duration-150 disabled:opacity-50 disabled:pointer-events-none";

type ButtonProps = BaseProps & ButtonHTMLAttributes<HTMLButtonElement>;

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = "primary", size = "md", className, ...props }, ref) => (
    <button
      ref={ref}
      className={clsx(base, variantClasses[variant], sizeClasses[size], className)}
      {...props}
    />
  )
);
Button.displayName = "Button";

interface LinkButtonProps extends BaseProps {
  href: string;
  children: React.ReactNode;
}

export function LinkButton({ href, variant = "primary", size = "md", className, children }: LinkButtonProps) {
  return (
    <Link href={href} className={clsx(base, variantClasses[variant], sizeClasses[size], className)}>
      {children}
    </Link>
  );
}
