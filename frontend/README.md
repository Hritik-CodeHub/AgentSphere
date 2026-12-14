# Agent Network frontend

The frontend is a React application built with Vite. Its source is organized by
responsibility:

- `src/axios/` configures the shared Axios client and response handling.
- `src/services/` exposes API services used by application features.
- `src/features/` contains feature pages and feature-specific state and logic.
- `src/components/` contains shared UI and layout components.
- `src/routes/` maps dashboard page keys and URL paths to page components using
  React Router.
- `src/constants/` and `src/utils/` hold shared constants and helpers.

## Development

Install dependencies with `npm install`, then run `npm run dev`. Set
`VITE_API_BASE_URL` when the backend is served from a different origin.
Dashboard pages use browser URLs such as `/overview`, `/agents`, and
`/settings`; the root path redirects to `/overview`.

Run `npm run lint` and `npm run build` to validate the frontend.

## React Hook Form fields

Pass `control` from `useForm` and use `rules` for validation. The field wrappers
display validation messages from React Hook Form:

```jsx
<CustomInputField
  control={control}
  name="email"
  label="Email"
  rules={{ required: 'Email is required' }}
/>
<CustomTextAreaField
  control={control}
  name="message"
  label="Message"
  rules={{ required: 'Message is required' }}
/>
```
