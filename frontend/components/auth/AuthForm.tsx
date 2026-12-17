"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { AuthShell } from "./AuthShell";
import { login, signup } from "@/lib/api/auth";
import { ApiError, errorText } from "@/lib/api/client";
import styles from "./auth.module.css";

type Mode = "login" | "signup";
type Field = "username" | "email" | "nickname" | "password" | "confirmation";
type Values = Record<Field, string>;
type Errors = Partial<Record<Field, string>>;
const blank: Values = { username: "", email: "", nickname: "", password: "", confirmation: "" };

function validateSignup(values: Values): Errors {
  const username = values.username.trim().toLowerCase();
  const email = values.email.trim();
  const nickname = values.nickname.trim();
  const errors: Errors = {};
  if (!/^[a-z0-9_]{1,20}$/.test(username)) {
    errors.username = "아이디는 영문 소문자, 숫자, _로 1자 이상 20자 이하로 입력하세요.";
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || email.length > 100) {
    errors.email = "이메일 형식으로 100자 이하로 입력하세요.";
  }
  if (nickname.length < 2 || nickname.length > 20) errors.nickname = "닉네임은 2~20자로 입력하세요.";
  if (!values.password.trim()) errors.password = "비밀번호를 입력하세요.";
  else if (values.password.length < 8 || values.password.length > 20) {
    errors.password = "비밀번호는 8자 이상 20자 이하로 입력하세요.";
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
  const [remember, setRemember] = useState(false);
  const [registered, setRegistered] = useState("");
  useEffect(() => {
    if (joining) return;
    const saved = localStorage.getItem("til.rememberedUsername");
    if (saved) {
      setRemember(true);
      setValues(previous => ({ ...previous, username: saved }));
    }
  }, [joining]);
  const errors = joining ? validateSignup(values) : {};
  const fields: Field[] = joining ? ["username", "email", "password", "confirmation", "nickname"] : ["username", "password"];
  const canSubmit = !pending && (joining
    ? !Object.keys(errors).length && !Object.values(serverErrors).some(Boolean)
    : Boolean(values.username.trim() && values.password.trim()));

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit || submitting.current) return;
    submitting.current = true;
    setPending(true);
    setMessage("");
    setServerErrors({});
    const username = values.username.trim().toLowerCase();
    const email = values.email.trim();
    const password = values.password;
    try {
      if (joining) {
        await signup({ username, email, password, nickname: values.nickname.trim() });
        setRegistered(values.nickname.trim());
      } else {
        await login({ username, password });
        if (remember) localStorage.setItem("til.rememberedUsername", username);
        else localStorage.removeItem("til.rememberedUsername");
        router.replace("/tils");
      }
    } catch (error) {
      if (!joining) {
        const invalidCredentials = error instanceof ApiError && [400, 401, 403, 422].includes(error.status);
        setMessage(invalidCredentials
          ? "아이디 또는 비밀번호가 맞지 않습니다."
          : "로그인할 수 없어요. 잠시 후 다시 시도해 주세요.");
      } else if (error instanceof ApiError && error.status === 409) {
        const field = (["username", "email", "nickname"] as const).find(name => typeof error.fields[name] === "string");
        if (field) setServerErrors({ [field]: error.fields[field] });
        else setMessage(error.message);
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
    username: "아이디",
    email: "이메일",
    nickname: "닉네임",
    password: "비밀번호",
    confirmation: "비밀번호 확인",
  };
  const hints: Partial<Record<Field, string>> = joining
    ? { username: "영문 소문자·숫자·밑줄(_) 1~20자", nickname: "앞뒤 공백 제외 2~20자", password: "8~20자" } : {};
  const placeholders: Record<Field, string> = {
    username: "아이디를 입력하세요",
    email: "example@email.com",
    nickname: "닉네임을 입력하세요",
    password: "비밀번호를 입력하세요",
    confirmation: "비밀번호를 다시 입력하세요",
  };
  const completion: Record<Field, string> = {
    username: "username",
    email: "email",
    nickname: "nickname",
    password: joining ? "new-password" : "current-password",
    confirmation: "new-password",
  };

  if (registered) return (
    <AuthShell wide>
      <h1>가입했어요. 로그인해 주세요.</h1>
      <strong>{registered} 님, 환영해요.</strong>
      <Link className={styles.primary} href="/login">로그인 화면으로</Link>
    </AuthShell>
  );
  return (
    <AuthShell wide={joining}>
          <div className={styles.heading}>
            <h1 id="auth-title">{title}</h1>
            {!joining && <p>TIL 학습 도우미에 로그인하세요.</p>}
          </div>
          {notice && !message && <p className={styles.notice} role="status">{notice}</p>}
          {message && <p className={styles.alert} role="alert">{message}</p>}
          <form className={joining ? styles.signupForm : styles.form} onSubmit={submit} noValidate>
            {fields.map(field => {
              const secret = field === "password" || field === "confirmation";
              const error = serverErrors[field] ?? (touched[field] ? errors[field] : undefined);
              const hint = hints[field];
              const statusId = field + "-description";
              return (
                <div className={field === "nickname" ? styles.fullField : styles.field} key={field}>
                  <div className={styles.labelRow}>
                    <label htmlFor={field}>{labels[field]}</label>
                    {joining && field === "username" && <small>&lt;{values.username.trim().toLowerCase() || "username"}&gt;으로 사용될 예정입니다</small>}
                  </div>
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
            {joining ? <div className={styles.fullField}>
              <label htmlFor="interests">관심사 (선택)</label>
              <input id="interests" disabled placeholder="관심사 등록 준비 중" />
            </div> : <>
              <label className={styles.remember}><input type="checkbox" checked={remember} onChange={event => {
                setRemember(event.target.checked);
                if (!event.target.checked) localStorage.removeItem("til.rememberedUsername");
              }} />아이디 기억하기</label>
              <nav className={styles.links}><Link href="/find-id">아이디 찾기</Link><Link href="/find-password">비밀번호 찾기</Link></nav>
            </>}
            <div className={styles.actions}>
              {joining && <Link className={styles.secondary} href="/login">로그인으로</Link>}
              <button className={styles.primary} type="submit" disabled={!canSubmit}>
                {pending ? (joining ? "가입하는 중…" : "로그인하는 중…") : joining ? "가입하기" : "로그인"}
              </button>
              {!joining && <Link className={styles.secondary} href="/signup">회원가입</Link>}
            </div>
          </form>
    </AuthShell>
  );
}
