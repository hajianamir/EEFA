"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { AlertTriangle, Zap } from "lucide-react";
import { login } from "@/lib/api";
import { useStore } from "@/lib/store";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const loginSchema = z.object({
  username: z.string().min(1, "Username is required."),
  password: z.string().min(1, "Password is required."),
});
type LoginForm = z.infer<typeof loginSchema>;

/** Sign-in page (Phase C, D27). Role authority comes from the verified JWT
    role (analyst/reviewer/manager/admin) — there is no client-side role
    switcher. Dev seed accounts are listed for local evaluation only. */
export default function LoginPage() {
  const router = useRouter();
  const setAuth = useStore((s) => s.setAuth);
  const [serverError, setServerError] = useState("");
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({ resolver: zodResolver(loginSchema), mode: "onBlur" });

  async function onSubmit(values: LoginForm) {
    setServerError("");
    try {
      const res = await login(values.username, values.password);
      setAuth(res.access_token, res.user);
      router.push("/");
      router.refresh();
    } catch (e: unknown) {
      setServerError(e instanceof Error && e.message ? `Sign-in failed: ${e.message}` : "Sign-in failed. Check your username and password.");
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-background p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="items-center text-center">
          <span className="mb-2 grid h-12 w-12 place-items-center rounded-2xl bg-primary text-primary-foreground" aria-hidden="true">
            <Zap className="h-6 w-6" />
          </span>
          <CardTitle as="h1" className="text-2xl">
            EEFA sign-in
          </CardTitle>
          <CardDescription>
            Energy Economy &amp; Financial Analysis — sign in with your assigned account. Your role (analyst, reviewer, manager, admin) is granted by the server
            token.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
            {serverError && (
              <p
                role="alert"
                className="flex items-start gap-2 rounded-md border border-destructive/40 bg-destructive/10 px-3 py-2 text-sm font-medium text-destructive"
              >
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{serverError}</span>
              </p>
            )}
            <div className="space-y-2">
              <Label htmlFor="username">Username</Label>
              <Input
                id="username"
                autoComplete="username"
                autoFocus
                aria-invalid={!!errors.username}
                aria-describedby={errors.username ? "username-error" : undefined}
                {...register("username")}
              />
              {errors.username && (
                <p id="username-error" role="alert" className="text-sm text-destructive">
                  {errors.username.message}
                </p>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                aria-invalid={!!errors.password}
                aria-describedby={errors.password ? "password-error" : undefined}
                {...register("password")}
              />
              {errors.password && (
                <p id="password-error" role="alert" className="text-sm text-destructive">
                  {errors.password.message}
                </p>
              )}
            </div>
            <Button type="submit" className="w-full" disabled={isSubmitting}>
              {isSubmitting ? "Signing in…" : "Sign in"}
            </Button>
          </form>
          <details className="mt-6">
            <summary>Local development accounts</summary>
            <p className="pt-2 text-sm text-muted-foreground">
              On a fresh local install the backend seeds four dev accounts (password = role + 123):
              <strong className="text-foreground"> analyst</strong>, <strong className="text-foreground">reviewer</strong>,{" "}
              <strong className="text-foreground">manager</strong>, <strong className="text-foreground">admin</strong>. Change these via{" "}
              <code>EEFA_SEED_&lt;ROLE&gt;_PASSWORD</code> before any shared deployment.
            </p>
          </details>
        </CardContent>
      </Card>
    </main>
  );
}
