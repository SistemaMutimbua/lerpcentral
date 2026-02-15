import api from "./api";

export const getInvoices = async () => {
  const res = await api.get("/financeiro/invoices/");
  return res.data;
};
