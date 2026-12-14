import { Controller } from 'react-hook-form'
import CustomInput from './CustomInput.jsx'

export default function CustomInputField({
  control,
  name,
  rules,
  defaultValue,
  shouldUnregister,
  disabled,
  ...inputProps
}) {
  return (
    <Controller
      control={control}
      defaultValue={defaultValue}
      disabled={disabled}
      name={name}
      render={({ field, fieldState }) => (
        <CustomInput
          {...inputProps}
          disabled={disabled}
          error={fieldState.error?.message}
          inputRef={field.ref}
          name={field.name}
          onBlur={field.onBlur}
          onChange={field.onChange}
          value={field.value ?? ''}
        />
      )}
      rules={rules}
      shouldUnregister={shouldUnregister}
    />
  )
}
