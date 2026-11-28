import { useCallback, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { api } from "./api";
import { ClaimDetail } from "./ClaimDetail";
import { ClaimQueue } from "./ClaimQueue";
import type {
  AuditEvent,
  ClaimDetail as ClaimDetailType,
  QueueClaim,
} from "./types";
import "./styles.css";

export function App() {
  const [claims, setClaims] = useState<QueueClaim[] | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [claim, setClaim] = useState<ClaimDetailType | null>(null);
  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [instructions, setInstructions] = useState("");
  const [view, setView] = useState<"claims" | "instructions">("claims");
  const [error, setError] = useState<string | null>(null);
  const [signingOff, setSigningOff] = useState(false);
  const [signOffError, setSignOffError] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    const result = await api.claims();
    setClaims(result);
    setSelectedId((current) => {
      if (current) return current;
      return result.length > 0 ? result[0].claim_id : null;
    });
  }, []);

  const loadClaim = useCallback(async (claimId: string) => {
    const [detail, events] = await Promise.all([
      api.claim(claimId),
      api.audit(claimId),
    ]);
    setClaim(detail);
    setAudit(events);
  }, []);

  useEffect(() => {
    void Promise.all([api.claims(), api.instructions()])
      .then(([result, agentInstructions]) => {
        setClaims(result);
        setSelectedId(result.length > 0 ? result[0].claim_id : null);
        setInstructions(agentInstructions);
      })
      .catch(() => {
        setError("The claims service is unavailable. Try again shortly.");
      });
  }, []);

  useEffect(() => {
    if (!selectedId) {
      return;
    }
    void Promise.all([api.claim(selectedId), api.audit(selectedId)])
      .then(([detail, events]) => {
        setClaim(detail);
        setAudit(events);
      })
      .catch(() => {
        setError("This claim could not be loaded.");
      });
  }, [selectedId]);

  useEffect(() => {
    const refresh = async () => {
      const requests = [loadQueue()];
      if (selectedId) requests.push(loadClaim(selectedId));
      await Promise.all(requests);
    };
    const timer = window.setInterval(() => {
      void refresh().catch(() => undefined);
    }, 1000);
    return () => {
      window.clearInterval(timer);
    };
  }, [loadClaim, loadQueue, selectedId]);

  const signOff = async () => {
    if (!selectedId) return;
    setSigningOff(true);
    setSignOffError(null);
    try {
      setClaim(await api.signOff(selectedId));
      setAudit(await api.audit(selectedId));
      await loadQueue();
    } catch {
      setSignOffError("Sign-off failed. The claim has not been changed.");
    } finally {
      setSigningOff(false);
    }
  };

  const selectClaim = (claimId: string) => {
    setClaim(null);
    setSelectedId(claimId);
  };

  let detailContent: ReactNode = <p>Loading claim…</p>;
  if (claims?.length === 0) {
    detailContent = (
      <p className="empty-state">Select a claim when one enters the queue.</p>
    );
  } else if (claim) {
    detailContent = (
      <ClaimDetail
        claim={claim}
        audit={audit}
        signingOff={signingOff}
        signOffError={signOffError}
        onSignOff={() => {
          void signOff();
        }}
      />
    );
  }

  let pageContent: ReactNode;
  if (error) {
    pageContent = (
      <main className="error-state" role="alert">
        <h1>Claims workspace unavailable</h1>
        <p>{error}</p>
      </main>
    );
  } else if (view === "instructions") {
    pageContent = (
      <main className="instructions-page">
        <p className="eyebrow">Read only</p>
        <h1>Agent instructions</h1>
        <pre>{instructions}</pre>
      </main>
    );
  } else {
    pageContent = (
      <main className="workspace">
        <aside className="queue-panel">
          <div className="queue-heading">
            <div>
              <p className="eyebrow">Handler workspace</p>
              <h1>Claims queue</h1>
            </div>
            <span>{claims?.length ?? 0} claims</span>
          </div>
          {claims ? (
            <ClaimQueue
              claims={claims}
              selectedId={selectedId}
              onSelect={selectClaim}
            />
          ) : (
            <p>Loading claims…</p>
          )}
        </aside>
        <section className="detail-pane">{detailContent}</section>
      </main>
    );
  }

  return (
    <div className="app-shell">
      <header className="site-header">
        <div>
          <span className="brand-mark">UC</span>
          <div>
            <strong>UnderCover</strong>
            <small>Oil and Gas inspired insurance claim pilot</small>
          </div>
        </div>
        <nav aria-label="Primary navigation">
          <button
            type="button"
            className={view === "claims" ? "active" : ""}
            onClick={() => {
              setView("claims");
            }}
          >
            Claims
          </button>
          <button
            type="button"
            className={view === "instructions" ? "active" : ""}
            onClick={() => {
              setView("instructions");
            }}
          >
            Agent instructions
          </button>
        </nav>
      </header>
      <div className="simulation-banner">
        Independent educational simulation · Synthetic data · No real payments
      </div>
      {pageContent}
    </div>
  );
}
