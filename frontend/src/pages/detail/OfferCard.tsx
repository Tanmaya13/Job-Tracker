import { useRef, useState, type FormEvent } from "react";
import { Modal } from "react-bootstrap";
import { api, ApiError, errorMessage } from "../../api";
import ConfirmDialog from "../../components/ConfirmDialog";
import FormField from "../../components/FormField";
import { GENERIC_ERROR } from "../../constants";
import { useToast } from "../../context/ToastContext";
import { formatDate, formatLakhs } from "../../format";
import { BUYOUTS } from "../../status";
import type { ApplicationDetail, Offer } from "../../types";

function startValues(offer: Offer | null) {
  return {
    fixed_ctc: offer?.fixed_ctc ?? "",
    variable: offer?.variable ?? "",
    joining_bonus: offer?.joining_bonus ?? "",
    esops_other: offer?.esops_other ?? "",
    buyout: offer?.buyout ?? "",
    joining_date: offer?.joining_date ?? "",
    location: offer?.location ?? "",
    benefits_notes: offer?.benefits_notes ?? "",
    decision_deadline: offer?.decision_deadline ?? "",
  };
}

// A blank amount is sent as null, anything else as a number.
const amount = (text: string) => (text.trim() === "" ? null : Number(text));

type FormProps = { applicationId: number; offer: Offer | null; onSaved: () => void; onClose: () => void };

function OfferForm({ applicationId, offer, onSaved, onClose }: FormProps) {
  const [values, setValues] = useState(startValues(offer));
  const [saving, setSaving] = useState(false);
  const sending = useRef(false);
  const [message, setMessage] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string[]>>({});

  function bind(key: keyof typeof values) {
    return { value: values[key], onChange: (e: { target: { value: string } }) => setValues({ ...values, [key]: e.target.value }) };
  }
  const errorsFor = (field: string) => (Array.isArray(fieldErrors[field]) ? fieldErrors[field] : undefined);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (sending.current) return;
    sending.current = true;
    setSaving(true);
    setMessage("");
    setFieldErrors({});
    const body = {
      ...values,
      fixed_ctc: amount(values.fixed_ctc),
      variable: amount(values.variable),
      joining_bonus: amount(values.joining_bonus),
      joining_date: values.joining_date || null,
      decision_deadline: values.decision_deadline || null,
    };
    try {
      if (offer) {
        await api.put(`offer/${offer.id}`, body);
      } else {
        await api.post("offer", { ...body, application_id: applicationId });
      }
      onSaved();
    } catch (e) {
      if (e instanceof ApiError) {
        setMessage(e.message);
        setFieldErrors(e.fieldErrors);
      } else {
        setMessage(GENERIC_ERROR);
      }
      sending.current = false;
      setSaving(false);
    }
  }

  return (
    <form onSubmit={save} noValidate>
      <Modal.Body>
        {message && (
          <div className="alert alert-danger" role="alert">
            {message}
          </div>
        )}
        <FormField label="Fixed CTC (lakhs per year)" name="offer_fixed" error={errorsFor("fixed_ctc")}>
          <input id="offer_fixed" type="number" step="0.01" min="0" className="form-control" {...bind("fixed_ctc")} />
        </FormField>
        <FormField label="Variable (lakhs per year)" name="offer_variable" error={errorsFor("variable")}>
          <input id="offer_variable" type="number" step="0.01" min="0" className="form-control" {...bind("variable")} />
        </FormField>
        <FormField label="Joining bonus (lakhs)" name="offer_bonus" error={errorsFor("joining_bonus")}>
          <input id="offer_bonus" type="number" step="0.01" min="0" className="form-control" {...bind("joining_bonus")} />
        </FormField>
        <FormField label="ESOPs / other" name="offer_esops" error={errorsFor("esops_other")}>
          <input id="offer_esops" className="form-control" {...bind("esops_other")} />
        </FormField>
        <FormField label="Notice buyout" name="offer_buyout" error={errorsFor("buyout")}>
          <select id="offer_buyout" className="form-select" {...bind("buyout")}>
            <option value="">Not set</option>
            {Object.entries(BUYOUTS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </FormField>
        <FormField label="Joining date" name="offer_joining" error={errorsFor("joining_date")}>
          <input id="offer_joining" type="date" className="form-control" {...bind("joining_date")} />
        </FormField>
        <FormField label="Location" name="offer_location" error={errorsFor("location")}>
          <input id="offer_location" className="form-control" {...bind("location")} />
        </FormField>
        <FormField label="Benefits and notes" name="offer_benefits" error={errorsFor("benefits_notes")}>
          <textarea id="offer_benefits" className="form-control" rows={3} {...bind("benefits_notes")} />
        </FormField>
        <FormField label="Decision deadline" name="offer_deadline" error={errorsFor("decision_deadline")}>
          <input id="offer_deadline" type="date" className="form-control" {...bind("decision_deadline")} />
        </FormField>
      </Modal.Body>
      <Modal.Footer>
        <button type="button" className="btn btn-outline-secondary" onClick={onClose}>
          Cancel
        </button>
        <button type="submit" className="btn btn-primary" disabled={saving}>
          Save
        </button>
      </Modal.Footer>
    </form>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="d-flex justify-content-between py-1 border-top">
      <span className="text-muted-jt">{label}</span>
      <span className="num">{value}</span>
    </div>
  );
}

export default function OfferCard({ application, onChanged }: { application: ApplicationDetail; onChanged: () => void }) {
  const { showToast } = useToast();
  const offer = application.offer;
  const [formOpen, setFormOpen] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);

  function saved() {
    setFormOpen(false);
    onChanged();
  }

  async function remove() {
    if (!offer) return;
    setBusy(true);
    try {
      await api.del(`offer/${offer.id}`);
      setConfirming(false);
      onChanged();
    } catch (e) {
      showToast(errorMessage(e),{ kind: "error" });
    }
    setBusy(false);
  }

  return (
    <section className="dash-card p-3 mb-3">
      <div className="d-flex justify-content-between align-items-center mb-2">
        <h2 className="h6 mb-0">Offer</h2>
        {offer ? (
          <div className="d-flex gap-2">
            <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setFormOpen(true)}>
              Edit offer
            </button>
            <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => setConfirming(true)}>
              Delete offer
            </button>
          </div>
        ) : (
          <button type="button" className="btn btn-sm btn-outline-primary" onClick={() => setFormOpen(true)}>
            Add offer
          </button>
        )}
      </div>
      {!offer && <p className="text-muted-jt mb-0">No offer yet.</p>}
      {offer && (
        <div>
          <Row label="Fixed CTC" value={formatLakhs(offer.fixed_ctc)} />
          <Row label="Variable" value={formatLakhs(offer.variable)} />
          <Row label="Joining bonus" value={formatLakhs(offer.joining_bonus)} />
          <Row label="Total" value={formatLakhs(offer.total_ctc)} />
          <Row label="ESOPs / other" value={offer.esops_other || "—"} />
          <Row label="Notice buyout" value={BUYOUTS[offer.buyout] ?? "—"} />
          <Row label="Joining date" value={offer.joining_date ? formatDate(offer.joining_date) : "—"} />
          <Row label="Location" value={offer.location || "—"} />
          <Row label="Decision deadline" value={offer.decision_deadline ? formatDate(offer.decision_deadline) : "—"} />
          {offer.benefits_notes && <Row label="Benefits and notes" value={offer.benefits_notes} />}
        </div>
      )}

      <Modal show={formOpen} onHide={() => setFormOpen(false)} centered>
        <Modal.Header closeButton>
          <Modal.Title as="h2" className="h5">
            {offer ? "Edit offer" : "Add offer"}
          </Modal.Title>
        </Modal.Header>
        <OfferForm applicationId={application.id} offer={offer} onSaved={saved} onClose={() => setFormOpen(false)} />
      </Modal>
      <ConfirmDialog
        show={confirming}
        title="Delete offer?"
        body="This offer will be removed. This cannot be undone."
        busy={busy}
        onConfirm={remove}
        onCancel={() => setConfirming(false)}
      />
    </section>
  );
}
