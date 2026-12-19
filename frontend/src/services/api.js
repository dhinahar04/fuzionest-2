import axios from "axios";
const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api";
const client = axios.create({
  baseURL: BASE_URL,
  timeout: 9e4
});
export function classifyApiError(err) {
  if (axios.isAxiosError(err)) {
    if (err.code === "ECONNABORTED" || err.message?.toLowerCase().includes("timeout")) {
      return {
        code: "REQUEST_TIMEOUT",
        title: "Request Timed Out",
        message: "The AI request timed out. Please try again."
      };
    }
    if (!err.response) {
      return {
        code: "BACKEND_UNREACHABLE",
        title: "Backend Unreachable",
        message: "Unable to connect to the backend server. Ensure FastAPI is running on port 8000."
      };
    }
    const status = err.response.status;
    const detail = err.response.data?.detail || "";
    if (status === 401 || status === 403) {
      return {
        code: "INVALID_API_KEY",
        title: "AI Configuration Error",
        message: detail || "The AI service configuration requires attention."
      };
    }
    if (status === 404) {
      return {
        code: "DOCUMENT_NOT_FOUND",
        title: "Not Found",
        message: detail || "The requested policy document or resource was not found."
      };
    }
    if (status === 429) {
      return {
        code: "RATE_LIMIT_EXCEEDED",
        title: "Rate Limit Exceeded",
        message: "The AI service is temporarily busy. Please wait a moment and retry."
      };
    }
    if (status >= 500) {
      return {
        code: "LLM_UNAVAILABLE",
        title: "AI Service Unavailable",
        message: detail || "The AI service is temporarily unavailable."
      };
    }
    return {
      code: "INVALID_RESPONSE",
      title: "Request Error",
      message: detail || "Unable to process the request."
    };
  }
  return {
    code: "UNKNOWN_ERROR",
    title: "Unexpected Error",
    message: err instanceof Error ? err.message : "An unexpected error occurred."
  };
}
export const api = {
  async getStatus(force = false) {
    const { data } = await client.get("/status", {
      params: force ? { force: true } : void 0
    });
    return data;
  },
  async listDocuments() {
    const { data } = await client.get("/documents");
    return data;
  },
  async uploadDocument(file, sourceUrl) {
    const form = new FormData();
    form.append("file", file);
    if (sourceUrl) form.append("source_url", sourceUrl);
    const { data } = await client.post("/documents/upload", form, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    return data;
  },
  async activateDocument(documentId) {
    const { data } = await client.post(`/documents/${documentId}/activate`);
    return data;
  },
  async deleteDocument(documentId) {
    await client.delete(`/documents/${documentId}`);
  },
  async reindexDocument(documentId) {
    const { data } = await client.post(`/documents/${documentId}/reindex`);
    return data;
  },
  async getDocumentChunks(documentId) {
    const { data } = await client.get(`/documents/${documentId}/chunks`);
    return data;
  },
  async getSuggestedQuestions(documentId, refresh = false) {
    const { data } = await client.get(
      `/documents/${documentId}/suggested-questions`,
      { params: refresh ? { refresh: true } : void 0 }
    );
    return data;
  },
  getDocumentPreviewUrl(documentId) {
    return `${BASE_URL}/documents/${documentId}/preview`;
  },
  async askQuestion(question, documentId, conversationId) {
    const { data } = await client.post("/chat/ask", {
      question,
      document_id: documentId,
      conversation_id: conversationId
    });
    return data;
  },
  async listConversations(search) {
    const { data } = await client.get("/conversations", {
      params: search ? { search } : void 0
    });
    return data;
  },
  async getConversation(conversationId) {
    const { data } = await client.get(`/conversations/${conversationId}`);
    return data;
  },
  async renameConversation(conversationId, title) {
    await client.patch(`/conversations/${conversationId}`, { title });
  },
  async deleteConversation(conversationId) {
    await client.delete(`/conversations/${conversationId}`);
  },
  async submitFeedback(messageId, rating, comment) {
    await client.post("/feedback", { message_id: messageId, rating, comment });
  }
};
