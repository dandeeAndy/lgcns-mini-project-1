"use client";

import { Button, ButtonLink } from "@/components/common/Button";
import { FormField, Input, Checkbox } from "@/components/common/Controls";
import { PasswordInput } from "@/components/common/PasswordInput";
import { AlertBanner, Toast } from "@/components/common/Feedback";
import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { AuthShell } from "@/components/common/AuthShell";
import { login, signup } from "@/lib/api/auth";
import { ApiError, errorText } from "@/lib/api/client";
import styles from "./auth.module.css";
import { passwordError } from "./validation";
import { useAvailability } from "./useAvailability";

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
  if (/[\u0000-\u001f\u007f]/.test(nickname)) errors.nickname = "닉네임에 줄바꿈이나 제어 문자는 쓸 수 없어요.";
  const invalidPassword = passwordError(values.password);
  if (invalidPassword) errors.password = invalidPassword;
  if (!values.confirmation || values.confirmation !== values.password) {
    errors.confirmation = "비밀번호를 동일하게 입력하세요.";
  }
  return errors;
}

export function AuthForm({ mode, notice }: {
  mode: Mode;
  notice?: string;
}) {
  const joining = mode === "signup";
  const [values, setValues] = useState(blank);
  const [touched, setTouched] = useState<Partial<Record<Field, boolean>>>({});
  const [serverErrors, setServerErrors] = useState<Errors>({});
  const [message, setMessage] = useState("");
  const [pending, setPending] = useState(false);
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
  const usernameCheck = useAvailability("username", values.username.trim().toLowerCase(), joining && !errors.username);
  const emailCheck = useAvailability("email", values.email.trim(), joining && !errors.email);
  const nicknameCheck = useAvailability("nickname", values.nickname.trim(), joining && !errors.nickname);
  const availability = { username: usernameCheck, email: emailCheck, nickname: nicknameCheck };
  const fields: Field[] = joining ? ["username", "email", "password", "confirmation", "nickname"] : ["username", "password"];
  const canSubmit = !pending && (joining
    ? !Object.keys(errors).length && !Object.values(serverErrors).some(Boolean) && Object.values(availability).every(check => check.available)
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
        // 로그인 전에 미리 받은 보호 화면 대신 새 세션으로 페이지를 요청한다.
        window.location.replace("/tils");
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
    ? { username: "영문 소문자·숫자·밑줄(_) 1~20자", nickname: "앞뒤 공백 제외 2~20자", password: "영문과 숫자 또는 특수문자를 포함한 8~20자" } : {};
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
    <AuthShell wide title="가입했어요. 로그인해 주세요.">
      <strong>{registered} 님, 환영해요.</strong>
      <ButtonLink size="large" variant="primary" href="/login">로그인 화면으로</ButtonLink>
    </AuthShell>
  );
  return (
    <AuthShell wide={joining} title={title} description={joining ? undefined : "TIL 학습 도우미에 로그인하세요."}>
      {notice && !message && <Toast inline>{notice}</Toast>}
      {message && <AlertBanner>{message}</AlertBanner>}
      <form className={joining ? styles.signupForm : styles.form} onSubmit={submit} noValidate>
        {fields.map(field => {
          const secret = field === "password" || field === "confirmation";
          const check = joining && (field === "username" || field === "email" || field === "nickname") ? availability[field] : undefined;
          const error = serverErrors[field] ?? (touched[field] ? errors[field] : undefined) ?? check?.error;
          const hint = check?.hint ?? hints[field];
          const descriptionId = field + "-description";
          const inputProps = {
            id: field,
            name: field,
            autoComplete: completion[field],
            placeholder: placeholders[field],
            value: values[field],
            disabled: pending,
            required: true,
            "aria-invalid": Boolean(error),
            "aria-describedby": error || hint ? descriptionId : undefined,
            onBlur: joining ? () => setTouched(previous => ({ ...previous, [field]: true })) : undefined,
            onChange: (event: ChangeEvent<HTMLInputElement>) => {
              const value = event.target.value;
              setValues(previous => ({ ...previous, [field]: value }));
              if (joining) setServerErrors(previous => ({ ...previous, [field]: undefined }));
            },
          };
          return <FormField compact key={field} htmlFor={field} label={labels[field]} error={error}
            errorId={descriptionId} hint={hint} className={field === "nickname" ? styles.fullField : undefined}
            labelNote={joining && field === "username" && `<${values.username.trim().toLowerCase() || "username"}>으로 사용될 예정입니다`}>
            {secret ? <PasswordInput {...inputProps} label={labels[field]} /> :
              <Input {...inputProps} type={field === "email" ? "email" : "text"} />}
            {check?.failed && <Button variant="text" disabled={pending} onClick={check.retry}>중복 확인 다시 시도</Button>}
          </FormField>;
        })}
        {joining ? <FormField compact className={styles.fullField} htmlFor="interests" label="관심사 (선택)">
          <Input id="interests" disabled placeholder="관심사 등록 준비 중" />
        </FormField> : <>
          <Checkbox checked={remember} onChange={event => {
            setRemember(event.target.checked);
            if (!event.target.checked) localStorage.removeItem("til.rememberedUsername");
          }}>아이디 기억하기</Checkbox>
          <nav className={styles.links}>
            <ButtonLink variant="text" href="/find-id">아이디 찾기</ButtonLink>
            <ButtonLink variant="text" href="/find-password">비밀번호 찾기</ButtonLink>
          </nav>
        </>}
        <div className={styles.actions}>
          {joining && <ButtonLink size="large" href="/login">로그인으로</ButtonLink>}
          <Button size="large" variant="primary" type="submit" disabled={!canSubmit}>
            {pending ? (joining ? "가입하는 중…" : "로그인하는 중…") : joining ? "가입하기" : "로그인"}
          </Button>
          {!joining && <ButtonLink size="large" href="/signup">회원가입</ButtonLink>}
        </div>
      </form>
    </AuthShell>
  );
}
