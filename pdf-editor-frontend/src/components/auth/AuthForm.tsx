import { FormEvent, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, LogIn, UserPlus } from "lucide-react";
import { authApi } from "../../api/authApi";
import { apiErrorMessage } from "../../api/client";
import { useAuthStore } from "../../store/authStore";

interface AuthFormProps {
  mode: "login" | "register";
  onSuccess?: () => void;
}

export function AuthForm({ mode, onSuccess }: AuthFormProps) {
  const queryClient = useQueryClient();
  const { setAuth } = useAuthStore();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const isRegister = mode === "register";

  const authMutation = useMutation({
    mutationFn: () =>
      isRegister
        ? authApi.register({ name: name.trim() || email.split("@")[0], email: email.trim(), password })
        : authApi.login({ email: email.trim(), password }),
    onSuccess: async (response) => {
      setAuth(response.access_token, response.user);
      setPassword("");
      await queryClient.invalidateQueries({ queryKey: ["documents"] });
      onSuccess?.();
    },
  });

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    authMutation.mutate();
  }

  return (
    <form className="space-y-4" onSubmit={handleSubmit}>
      {isRegister && (
        <label className="block">
          <span className="mb-1.5 block text-sm font-medium text-slate-300">Full name</span>
          <input
            className="w-full h-11 px-3 rounded-lg border border-slate-850 bg-slate-950/40 text-slate-100 placeholder-slate-600 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 transition-all duration-200"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Ayesha Khan"
            autoComplete="name"
          />
        </label>
      )}

      <label className="block">
        <span className="mb-1.5 block text-sm font-medium text-slate-300">Email address</span>
        <input
          className="w-full h-11 px-3 rounded-lg border border-slate-850 bg-slate-950/40 text-slate-100 placeholder-slate-600 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 transition-all duration-200"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          placeholder="you@company.com"
          type="email"
          autoComplete="email"
          required
        />
      </label>

      <label className="block">
        <span className="mb-1.5 block text-sm font-medium text-slate-300">Password</span>
        <input
          className="w-full h-11 px-3 rounded-lg border border-slate-850 bg-slate-950/40 text-slate-100 placeholder-slate-600 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 transition-all duration-200"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          placeholder="Enter your password"
          type="password"
          autoComplete={isRegister ? "new-password" : "current-password"}
          minLength={8}
          required
        />
      </label>

      {authMutation.isError && (
        <p className="rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-2 text-sm text-red-400">
          {apiErrorMessage(authMutation.error)}
        </p>
      )}

      <button className="flex items-center justify-center gap-2 h-11 w-full rounded-lg bg-indigo-600 text-white font-medium hover:bg-indigo-500 transition-all duration-200 shadow-[0_0_15px_rgba(79,70,229,0.25)]" disabled={authMutation.isPending}>
        {isRegister ? <UserPlus size={17} /> : <LogIn size={17} />}
        {authMutation.isPending ? "Working..." : isRegister ? "Create account" : "Sign in"}
        {!authMutation.isPending && <ArrowRight size={17} />}
      </button>
    </form>
  );
}
