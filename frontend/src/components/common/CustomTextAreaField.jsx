import { Controller } from 'react-hook-form'
import CustomTextArea from './CustomTextArea.jsx'

export default function CustomTextAreaField({
  control,
  name,
  rules,
  defaultValue,
  shouldUnregister,
  disabled,
  ...textAreaProps
}) {
  return (
    <Controller
      control={control}
      defaultValue={defaultValue}
      disabled={disabled}
      name={name}
      render={({ field, fieldState }) => (
        <CustomTextArea
          {...textAreaProps}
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
