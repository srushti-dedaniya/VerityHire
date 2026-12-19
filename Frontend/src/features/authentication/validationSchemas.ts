import { z } from 'zod'

const strongPassword = z
  .string()
  .min(8, 'Password must be at least 8 characters.')
  .regex(/[A-Z]/, 'Include at least one uppercase letter.')
  .regex(/[a-z]/, 'Include at least one lowercase letter.')
  .regex(/\d/, 'Include at least one number.')
  .regex(/[^A-Za-z0-9]/, 'Include at least one special character.')

export const loginSchema = z.object({
  email: z.string().trim().email('Enter a valid email address.'),
  password: z.string().min(1, 'Enter your password.'),
  remember_me: z.boolean(),
})

export type LoginFormValues = z.infer<typeof loginSchema>

export const studentRegisterSchema = z
  .object({
    full_name: z.string().trim().min(2, 'Enter your full name.').max(150),
    email: z.string().trim().email('Enter a valid email address.'),
    password: strongPassword,
    confirm_password: z.string().min(1, 'Confirm your password.'),
    university_name: z.string().trim().min(2, 'Enter your university or college.').max(250),
    degree: z.string().trim().min(2, 'Enter your degree program.').max(150),
    department: z.string().trim().min(2, 'Enter your department or major.').max(150),
    graduation_year: z
      .number({ error: 'Enter a valid graduation year.' })
      .int('Graduation year must be a whole number.')
      .min(1980, 'Year must be 1980 or later.')
      .max(2040, 'Year must be 2040 or earlier.'),
  })
  .refine((data) => data.password === data.confirm_password, {
    message: 'Passwords do not match.',
    path: ['confirm_password'],
  })

export type StudentRegisterFormValues = z.infer<typeof studentRegisterSchema>

export const hrRegisterSchema = z
  .object({
    full_name: z.string().trim().min(2, 'Enter your full name.').max(150),
    email: z.string().trim().email('Enter a valid work email address.'),
    password: strongPassword,
    confirm_password: z.string().min(1, 'Confirm your password.'),
    company_name: z.string().trim().min(2, 'Enter your company name.').max(200),
    company_website: z
      .string()
      .trim()
      .optional()
      .refine(
        (val) => !val || /^https?:\/\/.+/i.test(val),
        'Include http:// or https:// in the website URL.',
      ),
    designation: z.string().trim().min(2, 'Enter your role or designation.').max(150),
    industry: z.string().trim().min(2, 'Enter your industry.').max(150),
  })
  .refine((data) => data.password === data.confirm_password, {
    message: 'Passwords do not match.',
    path: ['confirm_password'],
  })

export type HRRegisterFormValues = z.infer<typeof hrRegisterSchema>

export const forgotPasswordSchema = z.object({
  email: z.string().trim().email('Enter a valid email address.'),
})

export type ForgotPasswordFormValues = z.infer<typeof forgotPasswordSchema>

export const resetPasswordSchema = z
  .object({
    token: z.string().trim().min(16, 'Enter the valid reset token from your link.'),
    new_password: strongPassword,
    confirm_password: z.string().min(1, 'Confirm your new password.'),
  })
  .refine((data) => data.new_password === data.confirm_password, {
    message: 'Passwords do not match.',
    path: ['confirm_password'],
  })

export type ResetPasswordFormValues = z.infer<typeof resetPasswordSchema>
