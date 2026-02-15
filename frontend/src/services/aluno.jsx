import api from "./api";

export const getAlunos = async () => {
  const res = await api.get("/alunos/");
  return res.data;
};

export const getAluno = async (id) => {
  const res = await api.get(`/alunos/${id}/`);
  return res.data;
};
