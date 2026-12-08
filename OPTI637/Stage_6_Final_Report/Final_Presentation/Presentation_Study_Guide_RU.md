# Репетиция устной защиты

Откройте [университетские слайды](Final_Presentation_University.pdf). Для первого прохода следуйте указаниям к рисункам. Для второго произнесите английский текст вслух, ориентируясь на расширенный вариант примерно 12:10 с паузами. Официальный регламент — 10 минут доклада и 5 минут вопросов; при строгом ограничении сократите вводные пояснения после хронометража. Математические подробности собраны в [карточках RU/EN](Questions_and_Answers_RU_EN.md).

## 1. Research question · 1:15

1. **Что должен понять слушатель.** Свяжите космическую мотивацию, почвообразование, площадь покрытия мхом, масштаб потока снимков и необходимость геометрической коррекции.
2. **Что сказать.** Объясните, что автоматическая обработка потока — цель; текущий метод извлекает ориентиры полуавтоматически, а затем автоматически оценивает коэффициент и корректирует растр.
3. **Куда указать.** Покажите базальт внутри рамы, затем проведите указателем вдоль верхнего металла.
4. **Для вопросов после выступления.** Физические свойства и биологию мха оставьте для обсуждения применения.
5. **Что запомнить.** Одна камера, четыре даты, один искомый эффективный коэффициент.

**Английский текст**

Biosphere 2 was originally built to study self-sustaining ecosystems for future space settlements, including possible settlements on the Moon and Mars.

Here, at the Landscape Evolution Observatory, or LEO, one major research question is how soil forms from initially barren crushed basalt. Basalt is also relevant to rocky materials on the Moon and Mars. Moss is one of the early colonizers. To monitor its spread, we need to measure the physical area covered by moss.

Several cameras collect images over time. A person can visually compensate for some geometric distortions in a single photograph, but manually correcting thousands of images is not practical. We need a mathematical correction operator that can process incoming images automatically.

My first step is to ask: can one radial distortion coefficient straighten the metal edges of this slope across different dates?

**Русский перевод**

Biosphere 2 первоначально построили для исследования самоподдерживающихся экосистем будущих космических поселений, в том числе возможных поселений на Луне и Марсе.

Здесь, в Landscape Evolution Observatory, или LEO, один из главных научных вопросов — как из исходно лишённого растительности измельчённого базальта образуется почва. Базальт также имеет отношение к горным породам Луны и Марса. Мох — один из первых организмов, заселяющих поверхность. Для отслеживания его распространения нам нужно измерять физическую площадь покрытия мхом.

Несколько камер собирают изображения с течением времени. Человек может интуитивно компенсировать некоторые геометрические искажения на одной фотографии, но вручную исправлять тысячи изображений непрактично. Нам нужен математический оператор коррекции, который сможет автоматически обрабатывать поступающие изображения.

Мой первый шаг — выяснить, может ли один коэффициент радиальной дисторсии выпрямить металлические кромки этого склона на снимках разных дат.

## 2. Why image geometry matters · 1:40

1. **Что должен понять слушатель.** Изгиб кромки и перспективное изменение формы имеют разную природу. Для полной калибровки известной геометрической информации мало.
2. **Что сказать.** После четырёх типов искажений перечислите шесть недоступных элементов полной калибровки. Положение и ориентация относятся к внешним параметрам и будущей привязке к склону; для текущего выпрямления они не нужны.
3. **Куда указать.** Сначала покажите квадрат, затем две зелёные сетки. У последней сетки укажите на прямые стороны трапеции.
4. **Для вопросов после выступления.** Формулы тангенциальной дисторсии и гомографии пригодятся в ответах на вопросы.
5. **Что запомнить.** Пять примеров. Два радиальных случая — бочкообразная и подушкообразная дисторсии.

**Английский текст**

Start with the square grid. Barrel and pincushion distortion bend it in opposite ways. Both are radial. Tangential distortion bends it unevenly. Perspective changes the apparent shape of a square but keeps its sides straight.

Raw photographs are not yet suitable for reliable comparison of physical moss-covered areas. We need to account for these geometric effects. With complete camera calibration, geometric correction and mapping to a known slope would be much more straightforward.

But in our actual data we do not have a complete calibration:

- First, the precise camera position relative to the slope.
- Second, the precise camera orientation angles.
- Third, the focal length and other intrinsic camera parameters.
- Fourth, the true center of lens distortion.
- Fifth, the lens distortion coefficients.
- Finally, the complete history of previous image processing.

What we do have is photographs, their dimensions, and metal edges that we assume are physically straight. I use these edges to estimate radial distortion. Tangential distortion and perspective mapping remain future work.

**Русский перевод**

Начнём с квадратной сетки. Бочкообразная и подушкообразная дисторсии изгибают её в противоположных направлениях. Обе радиальные. Тангенциальная дисторсия изгибает сетку несимметрично. Перспектива меняет видимую форму квадрата, но сохраняет его стороны прямыми.

Исходные фотографии ещё не подходят для надёжного сравнения физических площадей покрытия мхом. Нужно учесть эти геометрические эффекты. При полной калибровке камеры геометрическая коррекция и привязка к известному склону были бы значительно проще.

Однако для наших реальных данных полной калибровки нет:

- Во-первых, точного положения камеры относительно склона.
- Во-вторых, точных углов ориентации камеры.
- В-третьих, фокусного расстояния и других внутренних параметров камеры.
- В-четвёртых, истинного центра дисторсии объектива.
- В-пятых, коэффициентов дисторсии объектива.
- Наконец, полной истории предшествующей обработки изображения.

Зато у нас есть фотографии, их размеры и металлические кромки, которые мы считаем физически прямыми. Я использую эти кромки для оценки радиальной дисторсии. Тангенциальная дисторсия и перспективная привязка остаются задачами дальнейшей работы.

## 3. Radial distortion · 0:50

1. **Что должен понять слушатель.** Точки движутся вдоль лучей, а разные исходные радиусы дают разные смещения.
2. **Что сказать.** У одной точки проследите направление смещения. Затем сравните форму двух линий целиком.
3. **Куда указать.** Чёрная точка — центр. Серые лучи и оранжевые стрелки показывают движение. Тёмная и бирюзовая линии — одна внецентренная кромка до и после искажения. Пунктир проходит через центр.
4. **Для вопросов после выступления.** Доказательство идентифицируемости для доклада не требуется.
5. **Что запомнить.** Прямая через центр сохраняет прямолинейность при любом допустимом коэффициенте модели.

**Английский текст**

Follow one orange arrow. The point moves along a ray through the center. Now follow the solid edge from end to end. Its points move by different amounts, so it bends. The dashed line goes through the center and stays straight. Long edges near the margins give us the visible bend we need to estimate the coefficient.

**Русский перевод**

Проследите за одной оранжевой стрелкой. Точка движется по лучу через центр. Теперь проследите сплошную кромку от одного конца до другого. Её точки смещаются на разные расстояния, поэтому она изгибается. Пунктирная линия проходит через центр и остаётся прямой. Длинные кромки у границ кадра дают нам видимый изгиб, необходимый для оценки коэффициента.

## 4. From geometry to pixels · 1:50

1. **Что должен понять слушатель.** Для координаты ориентира и для яркости выходного пикселя нужны противоположные направления отображения.
2. **Что сказать.** Последовательно определите все обозначения: двумерные векторы x_d и x_u, скаляр k, норму координаты, прямое корректирующее отображение U_k и обратное D_k, функцию яркости f, вектор измерений g, непрерывно-дискретный оператор H_k и вектор ошибки η (эта, не ν). H_k — оператор формирования измерений, а не оператор коррекции.
3. **Куда указать.** В левом рисунке две стрелки сходятся к одному месту, а обведённый выход пуст. Справа стрелка идёт от выхода к промежутку между входными отсчётами. Это одномерная схема адресации; в двумерной фотографии билинейная интерполяция использует четыре отсчёта.
4. **Для вопросов после выступления.** Корни квадратного уравнения, якобиан и явные веса интерполяции оставьте для Q&A.
5. **Что запомнить.** Радиус угла равен единице. U переносит точки из искажённых координат в исправленные, D выполняет обратный поиск.

**Английский текст**

Let me define the notation. I measure position from the assumed image center and scale both axes so that the corners have radius one.

In the left formula, the two-dimensional vector x sub d is the position of a distorted point. The scalar k is the dimensionless radial distortion coefficient. The norm of x sub d is the distance from the center. The mapping U sub k sends this distorted coordinate to its corrected coordinate.

If I apply this mapping to every input pixel and round the positions, two pixels can land together while another output location stays empty. Look at the circled output.

Instead, in the right formula, the two-dimensional vector x sub u is a corrected output coordinate. The inverse mapping D sub k gives the corresponding distorted input coordinate. I use bilinear interpolation between neighboring input pixels to obtain its intensity.

The last equation is the forward imaging model from our course. The function f represents the ideal image intensity. The vector g contains measured pixel intensities. The continuous-to-discrete imaging operator H sub k combines geometric distortion and sampling. The vector eta represents measurement error.

For fixed k, operator H sub k is linear in intensity, but its dependence on k is nonlinear.

**Русский перевод**

Определю обозначения. Я отсчитываю положение от предполагаемого центра изображения и масштабирую обе оси так, чтобы радиус углов был равен единице.

В левой формуле двумерный вектор x_d — координата искажённой точки. Скаляр k — безразмерный коэффициент радиальной дисторсии. Норма x_d — расстояние от центра. Отображение U_k переводит искажённую координату в исправленную.

Если применить это отображение к каждому входному пикселю и округлить координаты, два пикселя могут попасть в одно место, а другое выходное место останется пустым. Посмотрите на обведённый выход.

Поэтому в правой формуле двумерный вектор x_u — исправленная выходная координата. Обратное отображение D_k даёт соответствующую искажённую входную координату. Для вычисления яркости я использую билинейную интерполяцию соседних входных пикселей.

Последнее уравнение — прямая модель формирования изображения из нашего курса. Функция f описывает идеальное распределение яркости. Вектор g содержит измеренные яркости пикселей. Непрерывно-дискретный оператор формирования изображения H_k объединяет геометрическое искажение и дискретизацию. Вектор η обозначает ошибку измерения.

При фиксированном k оператор H_k линеен по яркости, но его зависимость от k нелинейна.

## 5. Distortion estimation algorithm · 1:25

1. **Что должен понять слушатель.** Оценивается один k, но для каждой кромки каждой даты подбирается своя прямая. Оранжевый отрезок показывает величину, которая входит в критерий после возведения в квадрат.
2. **Что сказать.** Разграничьте ручной выбор ориентиров и автоматическое уточнение точки. Затем объясните шаги «исправить, подогнать прямую, измерить расстояние».
3. **Куда указать.** В A подписи T, L, R означают верх, левую и правую стороны. В B покажите нормаль от синей точки до зелёной прямой. Во вставках B и C одна и та же шкала нормальных отклонений верхней кромки. Сравните длины оранжевых отрезков.
4. **Для вопросов после выступления.** Вывод TLS через собственные значения и устройство численного поиска перенесены в Q&A.
5. **Что запомнить.** Одна группа — одна кромка одной даты. Внутри группы берётся средний квадрат ортогонального расстояния. Критерий — сумма этих средних. Числа под тремя панелями относятся только к учебным точкам.

**Английский текст**

The key idea of my method is to estimate the distortion coefficient using structural elements that are assumed to be physically straight. For each candidate coefficient, I correct the landmark coordinates, fit straight lines using Total Least Squares, and calculate the remaining straightness error. The optimal coefficient minimizes this error. Finally, I use the estimated coefficient to correct the entire image.

In the photographs, I mark guides and gaps by hand. Code finds gradient peaks and refines their positions to subpixel precision. Follow the top, left and right edges from A to C. In the small boxes, watch the orange distances shrink. I square them, average within each edge on each date, and sum those averages.

**Русский перевод**

Главная идея моего метода — оценить коэффициент дисторсии по конструктивным элементам, которые считаются физически прямыми. Для каждого пробного коэффициента я исправляю координаты ориентиров, подбираю прямые полным методом наименьших квадратов и вычисляю остаточную ошибку прямолинейности. Оптимальный коэффициент минимизирует эту ошибку. Наконец, с помощью оценённого коэффициента я исправляю всё изображение.

На фотографиях я вручную отмечаю направляющие и пропуски. Программа находит максимумы градиента и уточняет их положение с субпиксельной точностью. Проследите верхнюю, левую и правую кромки от A до C. Посмотрите во вставках, как укорачиваются оранжевые отрезки. Я возвожу их длины в квадрат, усредняю внутри каждой кромки на каждой дате и складываю эти средние.

## 6. Synthetic validation · 1:10

1. **Что должен понять слушатель.** На синтетике известен и оригинал, и внесённое искажение. Это даёт независимый эталон восстановления.
2. **Что сказать.** Значение коэффициента знает исследователь. Оцениватель получает зашумлённые точки. Ошибку яркости считают в одних и тех же координатах общей допустимой области.
3. **Куда указать.** Проследите наклонный отрезок слева направо через три растра. Покажите отдельно результат оценки и результат с истинным коэффициентом.
4. **Для вопросов после выступления.** Проверки влияния шума локализации, геометрии ориентиров, несовпадения центра и модели можно обсудить после доклада.
5. **Что запомнить.** 4056 × 3040. RMSE яркости 0,14521 → 0,01654, снижение 88,6%. При истинном коэффициенте 0,01455.

**Английский текст**

Since the true undistorted geometry of the Biosphere 2 photographs is unknown, we cannot directly measure the accuracy of the reconstruction. Therefore, I first conducted controlled synthetic experiments with known ground truth and known distortion parameters.

I distorted the original on the left. The estimator used noisy landmarks without seeing the true coefficient. Compare the reconstruction on the right with the original. On the common valid region, intensity error fell by about eighty-nine percent. Using the true coefficient gave a slightly smaller error.

**Русский перевод**

Поскольку истинная неискажённая геометрия фотографий Biosphere 2 неизвестна, мы не можем напрямую измерить точность реконструкции. Поэтому сначала я провёл контролируемые синтетические эксперименты с известным эталоном и известными параметрами искажения.

Я исказил оригинал слева. Оцениватель использовал зашумлённые ориентиры, не получая истинного коэффициента. Сравните реконструкцию справа с оригиналом. На общей допустимой области ошибка яркости снизилась примерно на восемьдесят девять процентов. Использование истинного коэффициента дало немного меньшую ошибку.

## 7. Real photograph: before and after · 1:20

1. **Что должен понять слушатель.** Одна и та же реальная кромка стала прямее. При сохранении прямоугольника результата часть исходной периферии выходит за рамку.
2. **Что сказать.** Сравните общие виды, затем дайте аудитории время рассмотреть нижние полосы.
3. **Куда указать.** Верхняя пара — исходный снимок и общая коррекция. Полосы используют один горизонтальный интервал и одинаковый масштаб, по вертикали следуют за кромкой. Здесь голубые точки обозначают отсчёты, а оранжевые линии — подогнанные прямые.
4. **Для вопросов после выступления.** Разбор отдельных боковых точек и проценты видимости оставьте для вопросов.
5. **Что запомнить.** P04, 1 января 2024. Для обеих полос взят общий k = −0,163743. На выходе все пиксели допустимы, часть исходных пикселей потеряна.

**Английский текст**

This PiCam photograph was taken on January first, twenty twenty-four. Here it is before and after correction. Follow the lower rim of the upper beam in the two enlarged strips. The cyan dots are the same samples. The orange line is fitted separately in each view. On the right, the dots follow the line more closely. The frame size stays fixed, so some source pixels near the margins move outside it. Every output pixel still has a source to read.

**Русский перевод**

Этот снимок PiCam сделан первого января 2024 года. Вот он до и после коррекции. Проследите нижний край верхней балки на двух увеличенных полосах. Голубые точки — одни и те же отсчёты. Оранжевая прямая подогнана отдельно для каждого вида. Справа точки располагаются ближе к прямой. Размер кадра фиксирован, поэтому некоторые исходные пиксели у края перемещаются за его пределы. При этом для каждого выходного пикселя есть исходная позиция, из которой можно получить яркость.

## 8. Validation and limitations · 1:45

1. **Что должен понять слушатель.** Слайд 7 демонстрирует результат общей подгонки, а слайд 8 отвечает на иной вопрос: сохраняет ли коэффициент пользу на снимке, не участвовавшем в его оценке? Четыре отдельные проверки показывают перенос коэффициента на исключённую дату той же камеры.
2. **Что сказать.** Прочитайте одну строку матрицы Fit/Test и соответствующую пару столбцов. При измерении ошибки на тестовой дате заново подгоняют прямую, но коэффициент уже зафиксирован. Общий результат 17,673 → 3,217 px — отдельная оценка на всех данных, не результат отложенной проверки.
3. **Куда указать.** В первой строке P01 исключена из подгонки. На графике P01 серая высота 18,08 px переходит в зелёную 3,16 px. Отдельно покажите общий результат справа под матрицей.
4. **Для вопросов после выступления.** Чувствительность к сдвигу центра и варианты состава ориентиров обсуждаются в Q&A.
5. **Что запомнить.** 4 даты × 3 кромки = 12 групп. Общий k ≈ −0,164. Общая ошибка 17,673 → 3,217 px. На исключённых датах снижение 80,60–82,52%. Абсолютные координаты по такой метрике определить нельзя.

**Английский текст**

The previous slide shows a correction using the coefficient fitted to all four photographs. But does the coefficient also work on a photograph that was not used to estimate it?

Look at the first row of the table. P01 is the test photograph. I estimate the scalar coefficient using only P02, P03 and P04. Then I keep that coefficient fixed and correct the landmarks on P01. I fit new straight lines to its three corrected edges only to measure their residual error, not to change the coefficient.

I repeat this experiment for each of the four dates. Each pair of bars compares the original and corrected straightness error on the test photograph. The error decreases by about eighty-one to eighty-three percent in every case.

Separately, using all twelve edge groups to estimate one coefficient gives about minus zero point one six four. The pooled straightness error falls from about seventeen point seven to three point two pixels.

This supports the use of a shared coefficient for the same camera across the studied dates. It does not prove absolute coordinate accuracy. The true distortion center is unknown, the left edge has the largest residuals, and some peripheral source pixels are lost.

**Русский перевод**

На предыдущем слайде показана коррекция с коэффициентом, оценённым по всем четырём фотографиям. Но работает ли этот коэффициент на фотографии, которая не использовалась для его оценки?

Посмотрите на первую строку таблицы. P01 — тестовая фотография. Я оцениваю скалярный коэффициент только по P02, P03 и P04. Затем фиксирую этот коэффициент и исправляю координаты ориентиров P01. Я заново подгоняю прямые к её трём исправленным кромкам только для измерения остаточной ошибки, а не для изменения коэффициента.

Я повторяю этот эксперимент для каждой из четырёх дат. Каждая пара столбцов сравнивает исходную и исправленную ошибку прямолинейности на тестовой фотографии. Во всех случаях ошибка снижается примерно на 81–83 процента.

Отдельно, при оценке одного коэффициента по всем двенадцати группам кромок, его значение составляет приблизительно минус 0,164. Общая ошибка прямолинейности снижается приблизительно с 17,7 до 3,2 пикселя.

Это обосновывает использование общего коэффициента для одной камеры на исследованных датах. Но не доказывает абсолютную точность координат. Истинный центр дисторсии неизвестен, у левой кромки наибольшие остаточные отклонения, и часть периферийных исходных пикселей теряется.

## 9. Conclusion and future work · 0:55

1. **Что должен понять слушатель.** Исправление геометрии — выполненный шаг к измерению площади мха. Физические единицы появятся после привязки изображения к поверхности.
2. **Что сказать.** Произнесите номера всех трёх пунктов вслух и указывайте на соответствующую строку. Отделите выполненную работу от будущих шагов.
3. **Куда указать.** Покажите три строки последовательно. Сначала геометрическая коррекция, затем привязка к склону, затем измерение отмеченных участков мха.
4. **Для вопросов после выступления.** Биомасса потребовала бы дополнительных биологических измерений или модели; текущий результат касается геометрии.
5. **Что запомнить.** Перенос проверен для четырёх дат PiCam 27 и принятого протокола. Для площади нужны выделение мха и масштаб на поверхности.

**Английский текст**

Point number one: completed. For PiCam 27, one shared radial distortion coefficient straightened the frame across four dates. All four held-out dates improved as well.

Point number two: our next step. We need to investigate the remaining lens and perspective effects and map image coordinates onto the slope using independent geometric references.

Point number three: our long-term goal. We can then identify moss patches and estimate their physical area within the retained field of view.

Thank you.

**Русский перевод**

Пункт номер один: выполнено. Для PiCam 27 один общий коэффициент радиальной дисторсии выпрямил кромки рамы на четырёх датах. Все четыре отложенные даты также показали улучшение.

Пункт номер два: наш следующий шаг. Нам нужно исследовать оставшиеся эффекты объектива и перспективы и связать координаты изображения со склоном с помощью независимых геометрических ориентиров.

Пункт номер три: наша долгосрочная цель. После этого мы сможем выделять участки мха и оценивать их физическую площадь в пределах сохранившегося поля зрения.

Спасибо.
