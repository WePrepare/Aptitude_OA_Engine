/** M10 — Aptitude / OA Engine · API client. One hook per backend endpoint, and no hook without one. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@ai/core";

import type { Analysis, AttemptState, CodingRound, Pattern, RecentAttempt, SectionView } from "./types";

const OA = "/v1/oa";

export const m10Keys = {
  patterns: ["m10", "patterns"] as const,
  recent: (cid: string) => ["m10", "recent", cid] as const,
  state: (aid: string) => ["m10", "state", aid] as const,
  analysis: (aid: string) => ["m10", "analysis", aid] as const,
};

export function usePatterns() {
  return useQuery({ queryKey: m10Keys.patterns, queryFn: () => api.get<Pattern[]>(`${OA}/patterns`), staleTime: Infinity });
}

export function useRecent(cid: string | null) {
  return useQuery({
    queryKey: m10Keys.recent(cid ?? ""),
    queryFn: () => api.get<RecentAttempt[]>(`${OA}/candidates/${cid}/attempts`),
    enabled: !!cid,
  });
}

export function writerFor(aid: string): string | null {
  return sessionStorage.getItem(`oa-writer:${aid}`);
}

export function useCreateAttempt() {
  return useMutation({
    mutationFn: async (b: { candidate_id: string; pattern_id: string; sections?: number[] }) => {
      const writer = crypto.randomUUID();
      const state = await api.post<AttemptState>(`${OA}/attempts`, { ...b, writer });
      sessionStorage.setItem(`oa-writer:${state.attempt_id}`, writer);
      return state;
    },
  });
}

/** The server's record of where the attempt stands, with the true time left. A refresh reads this and resumes. */
export function useAttemptState(aid: string | undefined) {
  return useQuery({
    queryKey: m10Keys.state(aid ?? ""),
    queryFn: () => api.get<AttemptState>(`${OA}/attempts/${aid}/state`),
    enabled: !!aid,
    retry: false,
    staleTime: 0,
  });
}

export function useStartSection(aid: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (section: number) => api.post<SectionView>(`${OA}/attempts/${aid}/sections/${section}/start`, { writer: writerFor(aid) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.state(aid) }),
  });
}

export interface Answer {
  section: number;
  item_id: string;
  chosen: string | null;
  marked?: boolean;
  revision?: string;
}

export function useAnswer(aid: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (b: Answer) =>
      api.post<SectionView & { created: boolean }>(`${OA}/attempts/${aid}/responses`, { ...b, writer: writerFor(aid) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.state(aid) }),
  });
}

export function useSubmitSection(aid: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (section: number) => api.post<SectionView>(`${OA}/attempts/${aid}/sections/${section}/submit`, { writer: writerFor(aid) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.state(aid) }),
  });
}

export function useAbandon(aid: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<AttemptState>(`${OA}/attempts/${aid}/abandon`, { writer: writerFor(aid) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.state(aid) }),
  });
}

export function useAnalysis(aid: string | undefined) {
  return useQuery({
    queryKey: m10Keys.analysis(aid ?? ""),
    queryFn: () => api.get<Analysis>(`${OA}/attempts/${aid}/analysis`),
    enabled: !!aid,
    retry: (count, err) => count < 2 && (err as { status?: number }).status === 409,
    retryDelay: 2100,
  });
}


export function useReportKey(aid: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ section, item_id }: { section: number; item_id: string }) =>
      api.post(`${OA}/attempts/${aid}/sections/${section}/reports`, { item_id }),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.analysis(aid) }),
  });
}


export function recordDisconnect(aid: string, section: number, began: string) {
  return api.post(`${OA}/attempts/${aid}/sections/${section}/disconnect`, { began, writer: writerFor(aid) });
}

export function useSaveProfile(aid: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (section: number) => api.post<{ written: boolean; note: string }>(`${OA}/attempts/${aid}/sections/${section}/profile`),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.analysis(aid) }),
  });
}

export function useCodingRound(aid: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (code: { problem: number; source: string } | null) => api.post<CodingRound>(
      `${OA}/attempts/${aid}/coding/${code === null ? "start" : "submit"}`, { ...code, writer: writerFor(aid) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.analysis(aid) }),
  });
}
