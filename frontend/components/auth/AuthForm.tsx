"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState, type FormEvent } from "react";
import { Brand } from "@/components/common/Brand";
import { login, signup } from "@/lib/api/auth";
import { ApiError, errorText } from "@/lib/api/client";
import styles from "./auth.module.css";

type Mode = "login" | "signup";
type Field = "email" | "nickname" | "password" | "confirmation";
type Values = Record<Field, string>;
type Errors = Partial<Record<Field, string>>;
const blank: Values = { email: "", nickname: "", password: "", confirmation: "" };

function validateSignup(values: Values): Errors {
  const email = values.email.trim();
  const nickname = values.nickname.trim();
  const errors: Errors = {};
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || email.length > 100) {
    errors.email = "이메일 형식으로 100자 이하로 입력하세요.";
  }
  if (nickname.length < 2 || nickname.length > 20) errors.nickname = "닉네임은 2~20자로 입력하세요.";
  if (!values.password.trim()) errors.password = "비밀번호를 입력하세요.";
  else if (values.password.length < 8 || values.password.length > 64) {
    errors.password = "비밀번호는 8자 이상 64자 이하로 입력하세요.";
  }
  if (!values.confirmation || values.confirmation !== values.password) {
    errors.confirmation = "비밀번호를 동일하게 입력하세요.";
  }
  return errors;
}

export function AuthForm({ mode, notice }: {
  mode: Mode;
  notice?: string;
}) {
  const router = useRouter();
  const joining = mode === "signup";
  const [values, setValues] = useState(blank);
  const [touched, setTouched] = useState<Partial<Record<Field, boolean>>>({});
  const [serverErrors, setServerErrors] = useState<Errors>({});
  const [message, setMessage] = useState("");
  const [pending, setPending] = useState(false);
  const [showPassword, setShowPassword] = useState<Partial<Record<Field, boolean>>>({});
  const submitting = useRef(false);
  const errors = joining ? validateSignup(values) : {};
  const fields: Field[] = joining ? ["email", "nickname", "password", "confirmation"] : ["email", "password"];
  const canSubmit = !pending && (joining
    ? !Object.keys(errors).length && !Object.values(serverErrors).some(Boolean)
    : Boolean(values.email.trim() && values.password.trim()));

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit || submitting.current) return;
    submitting.current = true;
    setPending(true);
    setMessage("");
    setServerErrors({});
    const email = values.email.trim();
    const password = values.password;
    try {
      if (joining) {
        await signup({ email, password, nickname: values.nickname.trim() });
        router.replace("/login?registered=1");
      } else {
        await login({ email, password });
        router.replace("/tils");
      }
    } catch (error) {
      if (!joining) {
        const invalidCredentials = error instanceof ApiError && [400, 401, 403, 422].includes(error.status);
        setMessage(invalidCredentials
          ? "이메일 또는 비밀번호가 맞지 않습니다."
          : "로그인할 수 없어요. 잠시 후 다시 시도해 주세요.");
      } else if (error instanceof ApiError && error.status === 409) {
        setServerErrors({ email: "이미 가입한 이메일입니다" });
      } else if (error instanceof ApiError && error.status === 400 && Object.keys(error.fields).length) {
        const fieldErrors = Object.fromEntries(fields.flatMap(field => typeof error.fields[field] === "string"
          ? [[field, error.fields[field]]] : []));
        setServerErrors(fieldErrors);
        if (!Object.keys(fieldErrors).length) setMessage(errorText(error, "입력값을 확인해 주세요."));
      } else {
        setMessage(errorText(error, "인증 서버에 연결할 수 없어요. 잠시 후 다시 시도해 주세요."));
      }
      submitting.current = false;
      setPending(false);
    }
  }

  const title = joining ? "회원가입" : "로그인";
  const labels: Record<Field, string> = {
    email: "이메일",
    nickname: "닉네임",
    password: "비밀번호",
    confirmation: "비밀번호 확인",
  };
  const hints: Partial<Record<Field, string>> = joining
    ? { nickname: "앞뒤 공백 제외 2~20자", password: "8~64자" } : {};
  const placeholders: Record<Field, string> = {
    email: "example@email.com",
    nickname: "닉네임을 입력하세요",
    password: "비밀번호를 입력하세요",
    confirmation: "비밀번호를 다시 입력하세요",
  };
  const completion: Record<Field, string> = {
    email: joining ? "email" : "username",
    nickname: "nickname",
    password: joining ? "new-password" : "current-password",
    confirmation: "new-password",
  };

  return (
    <>
      <main className={styles.main}>
        <section className={styles.card} aria-labelledby="auth-title">
          <Brand href="/login" />
          <div className={styles.heading}>
            <h1 id="auth-title">{title}</h1>
            {!joining && <p>내 TIL과 학습 튜터를 이용하려면 로그인하세요.</p>}
          </div>
          {notice && !message && <p className={styles.notice} role="status">{notice}</p>}
          {message && <p className={styles.alert} role="alert">{message}</p>}
          <form className={styles.form} onSubmit={submit} noValidate>
            {fields.map(field => {
              const secret = field === "password" || field === "confirmation";
              const error = serverErrors[field] ?? (touched[field] ? errors[field] : undefined);
              const hint = hints[field];
              const statusId = field + "-description";
              return (
                <div className={styles.field} key={field}>
                  <label htmlFor={field}>{labels[field]}</label>
                  <div className={styles.inputRow}>
                    <input
                      autoComplete={completion[field]}
                      id={field}
                      name={field}
                      type={secret && !showPassword[field] ? "password" : field === "email" ? "email" : "text"}
                      placeholder={placeholders[field]}
                      value={values[field]}
                      disabled={pending}
                      required
                      aria-invalid={Boolean(error)}
                      aria-describedby={error || hint ? statusId : undefined}
                      className={secret ? styles.secret : undefined}
                      onBlur={joining ? () => setTouched(previous => ({ ...previous, [field]: true })) : undefined}
                      onChange={event => {
                        const value = event.target.value;
                        setValues(previous => ({ ...previous, [field]: value }));
                        if (joining) setServerErrors(previous => ({ ...previous, [field]: undefined }));
                      }}
                    />
                    {secret && (
                      <button className={styles.toggle} type="button" aria-controls={field}
                        aria-label={labels[field] + (showPassword[field] ? " 숨기기" : " 보기")}
                        aria-pressed={Boolean(showPassword[field])}
                        onClick={() => setShowPassword(previous => ({ ...previous, [field]: !previous[field] }))}>
                        {showPassword[field] ? "숨기기" : "보기"}
                      </button>
                    )}
                  </div>
                  {(error || hint) && <p id={statusId} className={error ? styles.error : styles.help} aria-live="polite">{error ?? hint}</p>}
                </div>
              );
            })}
            <button className={styles.primary} type="submit" disabled={!canSubmit}>
              {pending ? (joining ? "가입하는 중…" : "로그인하는 중…") : joining ? "가입하기" : "로그인"}
            </button>
          </form>
          <p className={styles.alternate}>
            {joining ? "이미 계정이 있나요? " : "계정이 없나요? "}
            <Link href={joining ? "/login" : "/signup"}>{joining ? "로그인" : "회원가입"}</Link>
          </p>
        </section>
      </main>
    </>
  );
}
