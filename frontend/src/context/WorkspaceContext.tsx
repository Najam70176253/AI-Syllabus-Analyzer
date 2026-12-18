import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { extractErrorMessage, getSyllabus, listSyllabi } from "../api/client";
import type { SyllabusDetail, SyllabusSummaryRow } from "../types/syllabus";

interface WorkspaceContextValue {
  workspaceId: string;
  setWorkspaceId: (id: string) => void;
  syllabi: SyllabusSummaryRow[];
  activeSyllabus: SyllabusDetail | null;
  loadingList: boolean;
  loadingDetail: boolean;
  error: string | null;
  refreshList: () => Promise<void>;
  selectSyllabus: (id: number) => Promise<void>;
  setActiveSyllabus: React.Dispatch<React.SetStateAction<SyllabusDetail | null>>;
}

const WorkspaceContext = createContext<WorkspaceContextValue | undefined>(undefined);

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [workspaceId, setWorkspaceIdState] = useState<string>(() => {
    return localStorage.getItem("asa_workspace_id") || "default";
  });
  const [syllabi, setSyllabi] = useState<SyllabusSummaryRow[]>([]);
  const [activeSyllabus, setActiveSyllabus] = useState<SyllabusDetail | null>(null);
  const [loadingList, setLoadingList] = useState(false);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const setWorkspaceId = (id: string) => {
    const clean = id.trim() || "default";
    localStorage.setItem("asa_workspace_id", clean);
    setWorkspaceIdState(clean);
    setActiveSyllabus(null);
  };

  const selectSyllabus = useCallback(async (id: number) => {
    setLoadingDetail(true);
    setError(null);
    try {
      const detail = await getSyllabus(id);
      setActiveSyllabus(detail);
      localStorage.setItem("asa_active_syllabus_id", String(id));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoadingDetail(false);
    }
  }, []);

  const refreshList = useCallback(async () => {
    setLoadingList(true);
    setError(null);
    try {
      const items = await listSyllabi(workspaceId);
      setSyllabi(items);
      if (items.length > 0) {
        const savedId = Number(localStorage.getItem("asa_active_syllabus_id"));
        const target = items.find((i) => i.id === savedId) || items[0];
        await selectSyllabus(target.id);
      } else {
        setActiveSyllabus(null);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoadingList(false);
    }
  }, [workspaceId, selectSyllabus]);

  useEffect(() => {
    refreshList();
  }, [refreshList]);

  return (
    <WorkspaceContext.Provider
      value={{
        workspaceId,
        setWorkspaceId,
        syllabi,
        activeSyllabus,
        loadingList,
        loadingDetail,
        error,
        refreshList,
        selectSyllabus,
        setActiveSyllabus,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace() {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) throw new Error("useWorkspace must be used inside WorkspaceProvider");
  return ctx;
}
