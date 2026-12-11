/** M10 — Aptitude / OA Engine · routes. `oa` is a noun no other module's screens use. */

import { Route } from "react-router-dom";

import { SpokenPractice } from "./components/SpokenPractice";
import { OaHome } from "./components/OaHome";
import { OaResult } from "./components/OaResult";
import { OaRunner } from "./components/OaRunner";

export const m10Routes = (
  <Route key="m10">
    <Route path="/oa/spoken" element={<SpokenPractice />} />
    <Route path="/oa" element={<OaHome />} />
    <Route path="/oa/attempt/:attemptId" element={<OaRunner />} />
    <Route path="/oa/attempt/:attemptId/result" element={<OaResult />} />
  </Route>
);
