export default function Toast({ toast }) {
  return (
    <div id="toast" className={"toast " + (toast ? toast.kind : "")} role="status" aria-live="polite" hidden={!toast}>
      {toast ? toast.message : ""}
    </div>
  );
}
