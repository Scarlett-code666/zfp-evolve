/* Stage 3 experiment. Original inverse lifting routines below from ZFP 1.0.1
 * (same BSD license as upstream), retained verbatim for decoder equivalence.
 * Included only in encode3f.c: default serial FP32 3D fixed accuracy.
 */
/* inverse lifting transform of 4-vector */
static void
_t1(inv_lift, Int)(Int* p, ptrdiff_t s)
{
  Int x, y, z, w;
  x = *p; p += s;
  y = *p; p += s;
  z = *p; p += s;
  w = *p; p += s;

  /*
  ** non-orthogonal transform
  **       ( 4  6 -4 -1) (x)
  ** 1/4 * ( 4  2  4  5) (y)
  **       ( 4 -2  4 -5) (z)
  **       ( 4 -6 -4  1) (w)
  */
  y += w >> 1; w -= y >> 1;
  y += w; w <<= 1; w -= y;
  z += x; x <<= 1; x -= z;
  y += z; z <<= 1; z -= y;
  w += x; x <<= 1; x -= w;

  p -= s; *p = w;
  p -= s; *p = z;
  p -= s; *p = y;
  p -= s; *p = x;
}

/* inverse decorrelating 3D transform */
static void
_t2(inv_xform, Int, 3)(Int* p)
{
  uint x, y, z;
  /* transform along z */
  for (y = 0; y < 4; y++)
    for (x = 0; x < 4; x++)
      _t1(inv_lift, Int)(p + 1 * x + 4 * y, 16);
  /* transform along y */
  for (x = 0; x < 4; x++)
    for (z = 0; z < 4; z++)
      _t1(inv_lift, Int)(p + 16 * z + 1 * x, 4);
  /* transform along x */
  for (z = 0; z < 4; z++)
    for (y = 0; y < 4; y++)
      _t1(inv_lift, Int)(p + 4 * y + 16 * z, 1);
}


/* Return 0 for an unsupported configuration; caller must fall back or reject.
 * Whole bit planes only; no rate-limited partial planes or alternate rounding. */
size_t czfp_encode_reconstruct3f(zfp_stream* zfp, const float* p,
  size_t nx, size_t ny, size_t nz, ptrdiff_t sy, ptrdiff_t sz, float* q)
{
#if ZFP_ROUNDING_MODE != ZFP_ROUND_NEVER
  return 0;
#else
  uint bits = 1;
  cache_align_(Scalar fblock[BLOCK_SIZE]);
  if (REVERSIBLE(zfp) || !nx || !ny || !nz || nx>4 || ny>4 || nz>4) return 0;
  if (nx==4 && ny==4 && nz==4) _t2(gather, Scalar, 3)(fblock,p,1,sy,sz);
  else _t2(gather_partial, Scalar, 3)(fblock,p,nx,ny,nz,1,sy,sz);
  int emax = _t1(exponent_block, Scalar)(fblock, BLOCK_SIZE);
  uint maxprec = precision(emax, zfp->maxprec, zfp->minexp, DIMS);
  uint e = maxprec ? (uint)(emax + EBIAS) : 0;
  if (e) {
    cache_align_(Int iblock[BLOCK_SIZE]);
    cache_align_(UInt ublock[BLOCK_SIZE]);
    bits += EBITS;
    if(zfp->maxbits < bits || with_maxbits(zfp->maxbits-bits,maxprec,BLOCK_SIZE)) return 0;
    stream_write_bits(zfp->stream, 2*e+1, bits);
    _t1(fwd_cast, Scalar)(iblock, fblock, BLOCK_SIZE, emax);
    _t2(fwd_xform, Int, DIMS)(iblock);
    _t1(fwd_order, Int)(ublock, iblock, PERM, BLOCK_SIZE);
    uint minbits = zfp->minbits - MIN(bits,zfp->minbits);
    uint cbits = _t1(encode_ints, UInt)(zfp->stream,zfp->maxbits-bits,maxprec,ublock,BLOCK_SIZE);
    if (cbits < minbits) {
      stream_pad(zfp->stream,minbits-cbits);
      cbits=minbits;
    }
    bits += cbits;
    /* For complete bit planes, decoder obtains exactly upper maxprec bits of
     * each negabinary coefficient; missing planes are zero with ROUND_NEVER. */
    uint kmin = maxprec < 32 ? 32-maxprec : 0;
    UInt mask = ~(UInt)0 << kmin;
    for(uint i=0;i<BLOCK_SIZE;i++)
      iblock[PERM[i]]=(Int)(((ublock[i]&mask)^NBMASK)-NBMASK);
    _t2(inv_xform, Int, DIMS)(iblock);
    _t1(inv_cast, Scalar)(iblock,q,BLOCK_SIZE,emax);
  } else {
    stream_write_bit(zfp->stream,0);
    if(zfp->minbits>bits){stream_pad(zfp->stream,zfp->minbits-bits);bits=zfp->minbits;}
    for(uint i=0;i<BLOCK_SIZE;i++)q[i]=0;
  }
  return bits;
#endif
}
