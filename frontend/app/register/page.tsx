"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { FormField, inputClasses } from "@/components/ui/FormField";
import { Button } from "@/components/ui/Button";
import { register } from "@/lib/api";
import { ApiError } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [acceptTerms, setAcceptTerms] = useState(false);
  const [acceptPrivacy, setAcceptPrivacy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (!acceptTerms || !acceptPrivacy) {
      setError("You must accept the Terms of Service and Privacy Policy to register.");
      return;
    }

    setSubmitting(true);
    try {
      await register({
        full_name: fullName,
        email,
        password,
        accept_terms: acceptTerms,
        accept_privacy_policy: acceptPrivacy,
      });
      setDone(true);
      setTimeout(() => router.push("/login"), 1800);
    } catch (err) {
      if (err instanceof ApiError && err.status === 422) {
        setError("Please check your details — your password needs at least 10 characters mixing letters and numbers.");
      } else {
        setError(err instanceof Error ? err.message : "Unable to register. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (done) {
    return (
      <>
        <SiteHeader />
        <main className="mx-auto flex min-h-[70vh] max-w-md flex-col justify-center px-5 py-16 text-center sm:px-8">
          <h1 className="font-display text-2xl font-bold text-ivory-100">Account created</h1>
          <p className="mt-3 text-ivory-300">Taking you to the login page…</p>
        </main>
        <SiteFooter />
      </>
    );
  }

  return (
    <>
      <SiteHeader />
      <main className="mx-auto flex min-h-[70vh] max-w-md flex-col justify-center px-5 py-16 sm:px-8">
        <h1 className="font-display text-3xl font-bold text-ivory-100">Create your account</h1>
        <p className="mt-2 text-ivory-300">
          Join as a registered user. You can request Verified Contributor, Temple Representative or
          Researcher status after registering.
        </p>

        <form onSubmit={handleSubmit} className="mt-8 space-y-5">
          <FormField label="Full name" htmlFor="full_name">
            <input
              id="full_name"
              required
              minLength={2}
              className={inputClasses}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </FormField>

          <FormField label="Email address" htmlFor="email">
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              className={inputClasses}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </FormField>

          <FormField label="Password" htmlFor="password">
            <input
              id="password"
              type="password"
              required
              minLength={10}
              autoComplete="new-password"
              className={inputClasses}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <p className="mt-1.5 text-xs text-ivory-300/60">
              At least 10 characters, mixing letters with numbers or symbols.
            </p>
          </FormField>

          <div className="space-y-3 pt-1">
            <label className="flex items-start gap-2.5 text-sm text-ivory-300">
              <input
                type="checkbox"
                className="mt-0.5"
                checked={acceptTerms}
                onChange={(e) => setAcceptTerms(e.target.checked)}
              />
              I agree to the{" "}
              <Link href="/terms" className="text-saffron-400 hover:text-saffron-200">
                Terms of Service
              </Link>
            </label>
            <label className="flex items-start gap-2.5 text-sm text-ivory-300">
              <input
                type="checkbox"
                className="mt-0.5"
                checked={acceptPrivacy}
                onChange={(e) => setAcceptPrivacy(e.target.checked)}
              />
              I have read the{" "}
              <Link href="/privacy" className="text-saffron-400 hover:text-saffron-200">
                Privacy Policy
              </Link>
            </label>
          </div>

          {error && (
            <p role="alert" className="rounded-sm border border-red-800/50 bg-red-950/30 px-3.5 py-2.5 text-sm text-red-300">
              {error}
            </p>
          )}

          <Button type="submit" disabled={submitting} className="w-full">
            {submitting ? "Creating account…" : "Create account"}
          </Button>
        </form>

        <p className="mt-6 text-sm text-ivory-300">
          Already registered?{" "}
          <Link href="/login" className="text-saffron-400 hover:text-saffron-200">
            Log in
          </Link>
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
