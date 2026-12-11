import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Button, Card, PageHeader } from "@ai/core";

import { TASKS } from "../spokenPrompts";

export function SpokenPractice() {
  const [index, setIndex] = useState(0);
  const [phase, setPhase] = useState<"idle" | "requesting" | "recording">("idle");
  const [clip, setClip] = useState("");
  const [error, setError] = useState("");
  // One prompt of each of the six kinds; "another set" moves every kind on to its next prompt.
  const [round, setRound] = useState(() => Math.floor(Math.random() * 42));
  const recorder = useRef<MediaRecorder | null>(null);
  const generation = useRef(0);
  const task = TASKS[index];
  const prompt = task.prompts[round % task.prompts.length];

  useEffect(() => () => {
    generation.current++;
    if (recorder.current?.state === "recording") recorder.current.stop();
    window.speechSynthesis?.cancel();
  }, []);
  useEffect(() => () => { if (clip) URL.revokeObjectURL(clip); }, [clip]);

  async function record() {
    const current = ++generation.current;
    setError("");
    setPhase("requesting");
    let stream: MediaStream | undefined;
    try {
      window.speechSynthesis?.cancel();
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (current !== generation.current) { stream.getTracks().forEach(t => t.stop()); return; }
      const capture = new MediaRecorder(stream);
      recorder.current = capture;
      const chunks: Blob[] = [];
      capture.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      capture.onstop = () => {
        stream?.getTracks().forEach(t => t.stop());
        if (current !== generation.current) return;
        setClip(URL.createObjectURL(new Blob(chunks, { type: capture.mimeType })));
        setPhase("idle");
      };
      capture.start();
      setPhase("recording");
    } catch {
      stream?.getTracks().forEach(t => t.stop());
      if (current === generation.current) {
        setError("Microphone unavailable. Allow microphone access or practise the prompt aloud.");
        setPhase("idle");
      }
    }
  }

  return <main className="mx-auto max-w-3xl space-y-6 p-6">
    <PageHeader eyebrow="Spoken English" title="Listen to your response" subtitle="Six coaching exercises. Audio stays in this tab. Responses are unscored." />
    <Card title={task.name} eyebrow={`Exercise ${index + 1} of ${TASKS.length}`}>
      <p>{prompt.show}</p>
      {prompt.audio && (window.speechSynthesis
        ? <Button disabled={phase !== "idle"} onClick={() => { speechSynthesis.cancel(); speechSynthesis.speak(new SpeechSynthesisUtterance(prompt.audio)); }}>Play prompt</Button>
        : <p>{prompt.audio}</p>)}
      <div className="my-4">
        {phase === "recording" ? <Button onClick={() => recorder.current?.stop()}>Stop recording</Button>
          : <Button disabled={phase === "requesting"} onClick={() => void record()}>{phase === "requesting" ? "Waiting for microphone" : "Record response"}</Button>}
      </div>
      {error && <p role="alert">{error}</p>}
      {clip && <><audio aria-label="Your response" controls src={clip} /><p>{task.check}</p></>}
      <div className="mt-4">
        <Button variant="ghost" disabled={phase !== "idle"} onClick={() => {
          window.speechSynthesis?.cancel(); setRound(round + 1); setClip(""); setError("");
        }}>Another prompt</Button>
        {index + 1 < TASKS.length ? <Button disabled={phase !== "idle"} onClick={() => {
          window.speechSynthesis?.cancel(); setIndex(index + 1); setClip(""); setError("");
        }}>Next exercise</Button> : <Link to="/oa">Finish practice</Link>}
      </div>
    </Card>
  </main>;
}
