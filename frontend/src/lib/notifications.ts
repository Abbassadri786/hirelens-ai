export type Notice = { id: number; message: string; severity: "error" | "success" };

let nextId = 0;
let queue: Notice[] = [];
const listeners = new Set<() => void>();

function update(next: Notice[]) {
  queue = next;
  listeners.forEach((listener) => listener());
}

export function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function currentNotice() {
  return queue[0] ?? null;
}

export function notify(message: string, severity: Notice["severity"] = "error") {
  if (typeof window === "undefined" || !message || queue.some((item) => item.message === message))
    return;
  update([...queue.slice(0, 3), { id: ++nextId, message, severity }]);
}

export function dismiss(id: number) {
  update(queue.filter((item) => item.id !== id));
}
