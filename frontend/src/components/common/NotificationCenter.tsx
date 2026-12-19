"use client";

import { useSyncExternalStore } from "react";
import { Alert, Snackbar } from "@mui/material";
import { currentNotice, dismiss, subscribe } from "@/lib/notifications";

export function NotificationCenter() {
  const notice = useSyncExternalStore(subscribe, currentNotice, () => null);
  if (!notice) return null;
  const close = () => dismiss(notice.id);
  return (
    <Snackbar
      key={notice.id}
      open
      anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
      autoHideDuration={notice.severity === "error" ? 7000 : 3500}
      onClose={(_, reason) => {
        if (reason !== "clickaway") close();
      }}
    >
      <Alert
        severity={notice.severity}
        role={notice.severity === "error" ? "alert" : "status"}
        variant="filled"
        onClose={close}
        sx={{ maxWidth: 440, overflowWrap: "anywhere", boxShadow: 3 }}
      >
        {notice.message}
      </Alert>
    </Snackbar>
  );
}
