import { api } from "./client";

export function listApplications() {
  return api.get("/applications");
}

export function createApplication(payload) {
  return api.post("/applications", payload);
}

export function updateApplication(id, payload) {
  return api.patch(`/applications/${id}`, payload);
}

export function deleteApplication(id) {
  return api.delete(`/applications/${id}`);
}