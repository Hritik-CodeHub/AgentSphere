import { errorClass, fieldClass, hintClass, labelClass } from './formStyles.js'

export default function CustomInput({
  label,
  name,
  value,
  onChange,
  onBlur,
  inputRef,
  help,
  error,
  type = 'text',
  required = false,
  disabled = false,
  placeholder,
}) {
  const errorId = name ? `${name}-error` : undefined

  return (
    <label className="mb-4 block min-w-0">
      <span className={labelClass}>{label}</span>
      <input
        aria-describedby={error ? errorId : undefined}
        aria-invalid={Boolean(error)}
        className={fieldClass}
        disabled={disabled}
        name={name}
        onChange={(event) => onChange?.(event.target.value)}
        onBlur={onBlur}
        placeholder={placeholder}
        ref={inputRef}
        required={required}
        type={type}
        value={value}
      />
      {help && <small className={hintClass}>{help}</small>}
      {error && <small className={errorClass} id={errorId} role="alert">{error}</small>}
    </label>
  )
}
