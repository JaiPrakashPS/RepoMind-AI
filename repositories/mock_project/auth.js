const jwt = require('jsonwebtoken');

function authenticateToken(req, res, next) {
  const authHeader = req.headers['authorization'];
  const token = authHeader && authHeader.split(' ')[1]; // Expecting "Bearer <token>"

  if (token == null) {
    return res.status(401).json({ error: 'Access Denied: No Token Provided' });
  }

  jwt.verify(token, process.env.ACCESS_TOKEN_SECRET || 'supersecretkey', (err, user) => {
    if (err) {
      return res.status(403).json({ error: 'Access Denied: Invalid or Expired Token' });
    }
    req.user = user;
    next();
  });
}

module.exports = { authenticateToken };
