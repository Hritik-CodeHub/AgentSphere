import { errorClass, fieldClass, hintClass, labelClass } from './formStyles.js'

export default function CustomTextArea({
  label,
  name,
  value,
  onChange,
  onBlur,
  inputRef,
  help,
  error,
  disabled = false,
  rows = 4,
  required = false,
  placeholder,
}) {
  const errorId = name ? `${name}-error` : undefined

  return (
    <label className="mb-4 block min-w-0">
      <span className={labelClass}>{label}</span>
      <textarea
        aria-describedby={error ? errorId : undefined}
        aria-invalid={Boolean(error)}
        className={`${fieldClass} resize-y leading-6`}
        disabled={disabled}
        name={name}
        onChange={(event) => onChange(event.target.value)}
        onBlur={onBlur}
        placeholder={placeholder}
        ref={inputRef}
        required={required}
        rows={rows}
        value={value}
      />
      {help && <small className={hintClass}>{help}</small>}
      {error && <small className={errorClass} id={errorId} role="alert">{error}</small>}
    </label>
  )
}
