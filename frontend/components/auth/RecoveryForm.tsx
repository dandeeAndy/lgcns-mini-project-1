"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { findUsername, requestReset, confirmReset } from "@/lib/api/auth";
import { errorText } from "@/lib/api/client";
import { AuthShell } from "./AuthShell";
import styles from "./auth.module.css";

export function RecoveryForm({ password = false }: { password?: boolean }) {
  const [step, setStep] = useState<"email" | "reset" | "found" | "done">("email");
  const [email, setEmail] = useState("");
  const [result, setResult] = useState({ maskedUsername: "", maskedEmail: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [visible, setVisible] = useState<Record<string, boolean>>({});
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const data = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      if (step === "reset") {
        const key = String(data.get("key")).trim();
        const value = String(data.get("password"));
        if (data.get("confirmation") !== value) {
          setError("비밀번호를 동일하게 입력하세요.");
          return;
        }
        await confirmReset(key, value);
        setStep("done");
      } else if (password) {
        await requestReset(email.trim());
        setStep("reset");
      } else {
        setResult(await findUsername(email.trim()));
        setStep("found");
      }
    } catch (failure) {
      setError(errorText(failure, "요청을 처리하지 못했어요. 다시 시도해 주세요."));
    } finally {
      setBusy(false);
    }
  }
  const title = step === "found" ? "아이디 찾기 결과" : step === "done" ? "비밀번호를 바꿨어요" :
    step === "reset" ? "비밀번호 재설정" : password ? "비밀번호 찾기" : "아이디 찾기";
  return <AuthShell>
    <div className={styles.heading}>
      <h1>{title}</h1>
      <p>{step === "found" ? "입력 정보와 일치하는 계정을 찾았어요." : step === "done" ? "새 비밀번호로 다시 로그인해 주세요." :
        step === "reset" ? "메일로 받은 보안키와 새 비밀번호를 넣으세요." :
        password ? "가입 이메일로 재설정 보안키를 받아요." : "가입 이메일로 아이디를 조회하세요."}</p>
    </div>
    {step === "done" || step === "found" ? <>
      {step === "found" && <div className={styles.notice}><strong>아이디 {result.maskedUsername}</strong><p>가입 이메일 {result.maskedEmail}</p></div>}
      <Link className={styles.primary} href="/login">로그인 화면으로</Link>
    </> : <>
      <form key={step} className={styles.form} onSubmit={submit}>
        {step === "reset" ? <>
          <p className={styles.help}>보안키는 발급 후 30분 동안 유효해요.</p>
          <label className={styles.field}>보안키<input name="key" required autoComplete="one-time-code" placeholder="이메일로 받은 보안키" /></label>
          {["password", "confirmation"].map(name => <div key={name} className={styles.field}>
            <label htmlFor={name}>{name === "password" ? "새 비밀번호" : "새 비밀번호 확인"}</label>
            <div className={styles.inputRow}><input className={styles.secret} id={name} name={name} type={visible[name] ? "text" : "password"} required minLength={8} maxLength={20} autoComplete="new-password" />
              <button type="button" className={styles.toggle} aria-controls={name} aria-pressed={!!visible[name]} onClick={() => setVisible(current => ({ ...current, [name]: !current[name] }))}>{visible[name] ? "숨기기" : "보기"}</button>
            </div>
          </div>)}
        </> : <label className={styles.field}>이메일<input required type="email" autoComplete="email" placeholder="가입한 이메일을 입력하세요" value={email} onChange={event => setEmail(event.target.value)} /></label>}
        {error && <p role="alert" className={styles.error}>{error}</p>}
        <button className={styles.primary} disabled={busy}>{step === "reset" ? "비밀번호 바꾸기" : password ? "보안키 받기" : "아이디 찾기"}</button>
      </form>
      {step === "reset" ? <button type="button" className={styles.back} disabled={busy} onClick={() => { setError(""); setStep("email"); }}>보안키 다시 받기</button> :
        <><p className={styles.help}>{password ? "보안키는 발급 후 30분 동안 유효하며, 사용하면 만료돼요." : "입력한 이메일과 일치하는 계정의 아이디를 안내합니다."}</p><Link className={styles.back} href="/login">로그인으로 돌아가기</Link></>}
    </>}
  </AuthShell>;
}
