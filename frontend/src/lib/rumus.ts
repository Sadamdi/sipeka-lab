/** Angka ke LaTeX dengan koma desimal Indonesia. "{,}" mencegah LaTeX memberi spasi setelah koma. */
export const desimal = (n: number, digit: number) => n.toFixed(digit).replace('.', '{,}')
