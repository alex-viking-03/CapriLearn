
using CapriFrontendNew.Models.GameEngine;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Shapes;

namespace CapriFrontendNew.Views
{
    public partial class GameBoard : UserControl
    {
        private const double DesignCellSize = 80;

        private int _mapWidth = 5;
        private int _mapHeight = 5;

        private double _cellSize;
        private double _playerSize;

        private int _startX;
        private int _startY;

        private readonly Rectangle _player;
        private readonly List<UIElement> _entityVisuals = new();

        private readonly Dictionary<(int X, int Y), UIElement> _itemVisuals = new();

        public GameBoard()
        {
            InitializeComponent();

            _player = new Rectangle
            {
                RadiusX = 8,
                RadiusY = 8,
                Fill = Brushes.DodgerBlue
            };

            GameCanvas.Children.Add(_player);

            UpdateCellSizes();
            ResetPlayer();
        }

        // Загружает конфигурацию нового уровня.
        public void LoadLevel(GameLevelResponse level)
        {
            if (level.Width <= 0 || level.Height <= 0)
                throw new ArgumentException("Размеры игрового поля должны быть положительными.");

            _mapWidth = level.Width;
            _mapHeight = level.Height;

            UpdateCellSizes();
            CreateMap();

            var player = level.Entities.FirstOrDefault(
                entity => entity.Type == "Player"
            );

            if (player == null)
                throw new InvalidOperationException("На уровне отсутствует игрок.");

            _startX = player.X;
            _startY = player.Y;

            ResetPlayer();
            RenderEntities(level.Entities);
        }

        private void UpdateCellSizes()
        {
            // Viewbox chooses the smaller of the available-width and
            // available-height scale factors for the whole map. The design
            // cell remains square and the complete map stays centered/visible.
            _cellSize = DesignCellSize;
            double boardWidth = _cellSize * _mapWidth;
            double boardHeight = _cellSize * _mapHeight;

            _playerSize = _cellSize * 0.5;

            _player.Width = _playerSize;
            _player.Height = _playerSize;

            BoardSurface.Width = boardWidth;
            BoardSurface.Height = boardHeight;
            GameCanvas.Width = boardWidth;
            GameCanvas.Height = boardHeight;
        }

        private void CreateMap()
        {
            GameGrid.Children.Clear();

            GameGrid.Rows = _mapHeight;
            GameGrid.Columns = _mapWidth;

            for (int i = 0; i < _mapWidth * _mapHeight; i++)
            {
                var cell = new Border
                {
                    Background = Brushes.DarkSlateGray,
                    BorderBrush = Brushes.Gray,
                    BorderThickness = new Thickness(1),
                    Margin = new Thickness(2)
                };

                GameGrid.Children.Add(cell);
            }
        }

        public void RenderEntities(
            List<GameEntityResponse> entities,
            bool showCollectedItems = false)
        {
            foreach (var visual in _entityVisuals)
            {
                GameCanvas.Children.Remove(visual);
            }

            _entityVisuals.Clear();
            _itemVisuals.Clear();

            foreach (var entity in entities)
            {
                if (entity.Type == "Player")
                    continue;

                if (!entity.IsActive &&
                    !(showCollectedItems && entity.Type == "Item"))
                    continue;

                UIElement? visual = entity.Type switch
                {
                    "Exit" => CreateEntityVisual(Brushes.LimeGreen),
                    "Wall" => CreateEntityVisual(Brushes.DimGray),
                    "Item" => CreateEntityVisual(Brushes.Gold),
                    _ => null
                };

                if (visual == null)
                    continue;

                if (entity.Type == "Item")
                {
                    _itemVisuals[(entity.X, entity.Y)] = visual;
                }

                double visualSize = _cellSize * 0.5;
                double x = entity.X * _cellSize + (_cellSize - visualSize) / 2;
                double y = entity.Y * _cellSize + (_cellSize - visualSize) / 2;

                Canvas.SetLeft(visual, x);
                Canvas.SetTop(visual, y);

                GameCanvas.Children.Add(visual);
                _entityVisuals.Add(visual);
            }

            // Игрок всегда находится поверх остальных объектов.
            GameCanvas.Children.Remove(_player);
            GameCanvas.Children.Add(_player);
        }

        private Rectangle CreateEntityVisual(Brush color)
        {
            double size = _cellSize * 0.5;

            return new Rectangle
            {
                Width = size,
                Height = size,
                RadiusX = 8,
                RadiusY = 8,
                Fill = color
            };
        }

        public async Task PlayHistoryAsync(
            List<GameActionResultResponse> history)
        {
            foreach (var action in history)
            {
                if (!action.Success)
                    break;

                if (action.ActionType == "CollectAction")
                {
                    var position = (action.From.X, action.From.Y);

                    if (_itemVisuals.TryGetValue(position, out var itemVisual))
                    {
                        GameCanvas.Children.Remove(itemVisual);
                        _entityVisuals.Remove(itemVisual);
                        _itemVisuals.Remove(position);
                    }

                    continue;
                }

                if (action.ActionType != "MoveAction")
                    continue;

                double targetX = action.To.X * _cellSize +
                                 (_cellSize - _playerSize) / 2;

                double targetY = action.To.Y * _cellSize +
                                 (_cellSize - _playerSize) / 2;

                var animationX = new DoubleAnimation
                {
                    To = targetX,
                    Duration = TimeSpan.FromMilliseconds(300)
                };

                var animationY = new DoubleAnimation
                {
                    To = targetY,
                    Duration = TimeSpan.FromMilliseconds(300)
                };

                var animationTask = new TaskCompletionSource<bool>();

                animationY.Completed += (_, _) =>
                    animationTask.TrySetResult(true);

                _player.BeginAnimation(Canvas.LeftProperty, animationX);
                _player.BeginAnimation(Canvas.TopProperty, animationY);

                await animationTask.Task;
            }
        }

        public void ResetPlayer()
        {
            _player.BeginAnimation(Canvas.LeftProperty, null);
            _player.BeginAnimation(Canvas.TopProperty, null);

            double x = _startX * _cellSize +
                       (_cellSize - _playerSize) / 2;

            double y = _startY * _cellSize +
                       (_cellSize - _playerSize) / 2;

            Canvas.SetLeft(_player, x);
            Canvas.SetTop(_player, y);
        }
    }
}
