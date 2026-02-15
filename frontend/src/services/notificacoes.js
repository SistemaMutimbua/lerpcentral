import api from "./api";

export const getNotifications = async () => {
  const res = await api.get("/notificacoes/");
  return res.data;
};
