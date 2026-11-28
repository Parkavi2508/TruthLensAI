import { createContext, useContext, useState } from "react";

const VerificationContext = createContext(null);

export function VerificationProvider({ children }) {
  const [latestVerification, setLatestVerification] = useState(null);

  return (
    <VerificationContext.Provider
      value={{ latestVerification, setLatestVerification }}
    >
      {children}
    </VerificationContext.Provider>
  );
}

export function useVerification() {
  const ctx = useContext(VerificationContext);
  if (!ctx) {
    throw new Error("useVerification must be used inside VerificationProvider");
  }
  return ctx;
}
