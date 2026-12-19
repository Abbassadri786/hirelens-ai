// frontend/src/theme/index.ts
import { createTheme } from "@mui/material/styles";

export const theme = createTheme({
  palette: {
    mode: "light",
    primary: { main: "#6E473B", light: "#795044", dark: "#291C0E", contrastText: "#FFF9F1" },
    secondary: { main: "#79523E", light: "#A78D78", dark: "#52362B" },
    success: { main: "#346348", light: "#477254" },
    warning: { main: "#905608", light: "#945E18" },
    error: { main: "#A12F29", light: "#AE4234" },
    info: { main: "#455F68" },
    background: { default: "#F8F3EC", paper: "#FFFCF7" },
    text: { primary: "#291C0E", secondary: "#68564A" },
    divider: "#E1D4C2",
  },
  typography: {
    fontFamily: '"Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, sans-serif',
    h1: { fontFamily: "Georgia, serif", fontWeight: 500, letterSpacing: "-0.04em" },
    h2: { fontWeight: 750, letterSpacing: "-0.03em" },
    h3: { fontWeight: 700, letterSpacing: "-0.02em" },
    h4: { fontWeight: 700, letterSpacing: "-0.02em" },
    h5: { fontWeight: 650, letterSpacing: "-0.01em" },
    h6: { fontWeight: 650 },
    subtitle1: { color: "#68564A" },
    body1: { fontSize: "0.925rem", lineHeight: 1.6 },
    body2: { fontSize: "0.85rem", lineHeight: 1.5 },
    button: { textTransform: "none", fontWeight: 600, letterSpacing: "0.01em" },
  },
  shape: {
    borderRadius: 10,
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: { backgroundColor: "#F8F3EC" },
        ":focus-visible": { outlineColor: "#6E473B" },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          backgroundColor: "#FFFCF7",
          border: "1px solid #E1D4C2",
          boxShadow: "0 4px 16px rgba(41,28,14,.04)",
          borderRadius: 14,
        },
      },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: { borderRadius: 8, padding: "8px 18px" },
        outlinedPrimary: { borderColor: "#A78D78" },
      },
    },
    MuiOutlinedInput: {
      styleOverrides: { notchedOutline: { borderColor: "#BEB5A9" } },
    },
    MuiChip: {
      styleOverrides: {
        root: {
          borderRadius: 6,
          fontWeight: 600,
          fontSize: "0.75rem",
        },
      },
    },
  },
});
