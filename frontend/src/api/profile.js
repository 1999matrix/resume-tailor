import { api } from "./client";

export function getProfile() {
  return api.get("/profile");
}

export function updateProfile(data) {
  return api.put("/profile", data);
}

export function listWorkExperiences() {
  return api.get("/profile/work-experiences");
}

export function createWorkExperience(data) {
  return api.post("/profile/work-experiences", data);
}

export function createExperienceBullet(workExperienceId, data) {
  return api.post(`/profile/work-experiences/${workExperienceId}/bullets`, data);
}

export function listSkills() {
  return api.get("/profile/skills");
}

export function createSkill(data) {
  return api.post("/profile/skills", data);
}

export function verifyEntity(payload) {
  return api.post("/profile/verify", payload);
}

export function uploadDocument(file) {
  const form = new FormData();
  form.append("file", file);
  return api.post("/documents/upload", form);
}