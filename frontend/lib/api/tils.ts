import type { TilGateway } from "@/components/til/types";
import { request } from "./client";

export const tilGateway: TilGateway = {
  categories: () => request("categories"),
  list: ({ categoryId, q, page, from, to }) => {
    const query = new URLSearchParams({ page: String(page) });
    if (q) query.set("q", q);
    if (categoryId !== undefined) query.set("categoryId", String(categoryId));
    if (from) query.set("from", from);
    if (to) query.set("to", to);
    return request("tils?" + query);
  },
  detail: id => request("tils/" + id),
  create: body => request("tils", { method: "POST", body }),
  update: (id, body) => request("tils/" + id, { method: "PUT", body }),
  remove: id => request("tils/" + id, { method: "DELETE" }),
};
