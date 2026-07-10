export const validators = {
  required: (message: string = '此项为必填') => ({
    required: true,
    message,
    trigger: 'blur' as const,
  }),
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 32, message: '用户名长度 3-32 位', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 32, message: '密码长度 6-32 位', trigger: 'blur' },
  ],
  email: [
    { type: 'email' as const, message: '邮箱格式不正确', trigger: 'blur' },
  ],
}
