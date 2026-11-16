/** M10 — Aptitude / OA Engine · API client. One hook per backend endpoint, and no hook without one. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@ai/core";

import type { Analysis, AttemptState, Pattern, RecentAttempt, SectionView } from "./types";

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

export function useCreateAttempt() {
  return useMutation({
    mutationFn: (b: { candidate_id: string; pattern_id: string }) => api.post<AttemptState>(`${OA}/attempts`, b),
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
    mutationFn: (section: number) => api.post<SectionView>(`${OA}/attempts/${aid}/sections/${section}/start`),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.state(aid) }),
  });
}

export function useAnswer(aid: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (b: { section: number; item_id: string; chosen: string | null }) =>
      api.post<SectionView & { created: boolean }>(`${OA}/attempts/${aid}/responses`, b),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.state(aid) }),
  });
}

export function useSubmitSection(aid: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (section: number) => api.post<SectionView>(`${OA}/attempts/${aid}/sections/${section}/submit`),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.state(aid) }),
  });
}

export function useAbandon(aid: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<AttemptState>(`${OA}/attempts/${aid}/abandon`),
    onSuccess: () => qc.invalidateQueries({ queryKey: m10Keys.state(aid) }),
  });
}

export function useAnalysis(aid: string | undefined) {
  return useQuery({
    queryKey: m10Keys.analysis(aid ?? ""),
    queryFn: () => api.get<Analysis>(`${OA}/attempts/${aid}/analysis`),
    enabled: !!aid,
    retry: false,
  });
}
