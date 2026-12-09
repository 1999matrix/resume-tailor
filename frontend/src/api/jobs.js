import { api } from "./client";

export function listJobDescriptions() {
  return api.get("/job-descriptions");
}

export function createJobDescription(body) {
  return api.post("/job-descriptions", body);
}

export function analyzeJob(id, replace = false) {
  return api.post(`/job-descriptions/${id}/analyze`, { replace });
}

export function listRequirements(id) {
  return api.get(`/job-descriptions/${id}/requirements`);
}

export function matchJob(id) {
  return api.post(`/job-descriptions/${id}/match`, {});
}

export function getScores(id) {
  return api.get(`/job-descriptions/${id}/scores`);
}

export function optimizeJob(id, resumeTemplateId, versionLabel) {
  return api.post(`/job-descriptions/${id}/optimize`, {
    resume_template_id: resumeTemplateId,
    version_label: versionLabel || undefined,
  });
}

export function getResumeVersion(id) {
  return api.get(`/resume-versions/${id}`);
}

export function approveBullet(resumeVersionId, bulletId, content) {
  return api.post(`/resume-versions/${resumeVersionId}/bullets/${bulletId}/approve`, {
    content: content ?? undefined,
  });
}

export function rejectBullet(resumeVersionId, bulletId) {
  return api.post(`/resume-versions/${resumeVersionId}/bullets/${bulletId}/reject`);
}