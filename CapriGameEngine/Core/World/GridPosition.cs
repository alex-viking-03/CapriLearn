using System;
using System.Collections.Generic;
using System.Text;

namespace CapriGameEngine.Core.World
{
    public readonly struct GridPosition
    {
        public int X { get; }
        public int Y { get; }
        public GridPosition(int x, int y)
        {
            X = x;
            Y = y;
        }

        public GridPosition Move(int x, int y)
        {
            return new GridPosition(X + x, Y + y);
        }
    }
}
