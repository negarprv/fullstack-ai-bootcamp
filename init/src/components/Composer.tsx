// The box at the bottom of the page: steps 4 and 5 of the task.

export type ComposerProps = {
  /** A reply is waiting or streaming. */
  busy: boolean;
  onSend: (text: string, file: File | null) => void;
  onStop: () => void;
};

export function Composer(props: ComposerProps) {
  // TODO: steps 4 and 5
  return <p className="p-4 text-sm text-rose-600">Composer هنوز نوشته نشده است ({props.busy ? "busy" : "idle"}).</p>;
}
