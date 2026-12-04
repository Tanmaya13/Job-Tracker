import { useState } from "react";
import { Link } from "react-router";
import { X } from "lucide-react";
import { api, errorMessage } from "../../api";
import { useToast } from "../../context/ToastContext";
import type { ApplicationDetail, Contact, Page } from "../../types";
import ContactFormModal from "../ContactFormModal";

export default function ContactsCard({ application, onChanged }: { application: ApplicationDetail; onChanged: () => void }) {
  const { showToast } = useToast();
  const [options, setOptions] = useState<Contact[] | null>(null); // null = "Link contact" not pressed yet
  const [chosen, setChosen] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  async function run(call: () => Promise<unknown>) {
    setBusy(true);
    try {
      await call();
      onChanged();
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
    }
    setBusy(false);
  }

  async function openLinkPicker() {
    try {
      const page = await api.post<Page<Contact>>("contact/list", { page_size: 200, order_by: "name" });
      setOptions(page.results.filter((c) => !application.contact_ids.includes(c.id)));
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
    }
  }

  async function link() {
    await run(() => api.post(`application/${application.id}/contact/${chosen}`));
    setOptions(null);
    setChosen("");
  }

  // A contact made here is linked straight away.
  async function created(contact: Contact) {
    setFormOpen(false);
    await run(() => api.post(`application/${application.id}/contact/${contact.id}`));
  }

  return (
    <section className="dash-card p-3 mb-3">
      <div className="d-flex justify-content-between align-items-center mb-2 gap-2">
        <h2 className="h6 mb-0">Contacts</h2>
        <div className="d-flex gap-2">
          <button type="button" className="btn btn-sm btn-outline-primary" onClick={openLinkPicker}>
            Link contact
          </button>
          <button type="button" className="btn btn-sm btn-outline-primary" onClick={() => setFormOpen(true)}>
            New contact
          </button>
        </div>
      </div>
      {application.contacts.length === 0 && <p className="text-muted-jt">No contacts linked.</p>}
      <ul className="list-unstyled">
        {application.contacts.map((c) => (
          <li key={c.id} className="d-flex justify-content-between align-items-center py-1">
            <Link to={`/contacts/${c.id}`}>{c.name}</Link>
            <button
              type="button"
              className="btn btn-sm btn-outline-secondary"
              aria-label={`Unlink ${c.name}`}
              disabled={busy}
              onClick={() => run(() => api.del(`application/${application.id}/contact/${c.id}`))}
            >
              <X size={16} aria-hidden="true" />
            </button>
          </li>
        ))}
      </ul>
      {options && (
        <div className="d-flex gap-2 align-items-end">
          <div className="flex-grow-1">
            <label htmlFor="link_contact" className="form-label mb-1">
              Contact to link
            </label>
            <select id="link_contact" className="form-select form-select-sm" value={chosen} onChange={(e) => setChosen(e.target.value)}>
              <option value="">{options.length === 0 ? "No other contacts" : "Choose a contact"}</option>
              {options.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
          <button type="button" className="btn btn-sm btn-primary" disabled={!chosen || busy} onClick={link}>
            Link
          </button>
        </div>
      )}
      <ContactFormModal show={formOpen} defaultCompany={application.company.name} onSaved={created} onClose={() => setFormOpen(false)} />
    </section>
  );
}
