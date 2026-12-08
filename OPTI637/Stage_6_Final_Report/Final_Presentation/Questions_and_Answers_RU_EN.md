# Вопросы к защите · Questions and answers

Для репетиции прочитайте вопрос на английском и ответьте вслух. Русская формулировка помогает проверить смысл. Номера слайдов отсылают к [презентации](Final_Presentation_University.pdf).

## 1. Почему выбрана модель деления? · слайд 4

**RU.** Один параметр описывает основной видимый изгиб длинных кромок. У модели есть явное обратное преобразование, поэтому для каждого выходного пикселя можно сразу найти место выборки на исходном снимке.

**EN. Why choose the division model?** One parameter captures the dominant radial bowing visible in long edges. Its analytical inverse also gives a direct lookup for backward image sampling.

## 2. Зачем подбирать один общий коэффициент? · слайд 1

**RU.** На четырёх датах видны одни и те же три физические кромки. Общий коэффициент описывает повторяющуюся геометрию, а исключение даты из подгонки проверяет, переносится ли эта оценка на другой кадр.

**EN. Why estimate a single coefficient?** Four dates repeat the same three physical edge types. A scalar fit is transparent, and held-out dates directly test whether it captures useful common structure.

## 3. Почему центр дисторсии выбран в центре изображения? · слайд 4

**RU.** Геометрический центр однозначно задаётся размерами кадра. При выбранном масштабе расстояние от центра до угла равно единице. Чувствительность результата к положению центра проверяли отдельно, сдвигая его.

**EN. Why use the geometric center?** It is fixed by the image dimensions and makes the corner radius one. Center shifts were tested separately. They characterize sensitivity to plausible choices of center.

## 4. Почему оператор формирования изображения линеен при фиксированной геометрии? · слайд 4

**RU.** В каждой заданной точке значение линейной комбинации изображений равно той же комбинации их значений. На фиксированной допустимой области выборка и билинейная интерполяция с заданными весами сохраняют это свойство.

**EN. Why is the forward model linear for fixed geometry?** Evaluation at a prescribed coordinate preserves linear combinations. Sampling and the four fixed bilinear weights do too, on the fixed valid region.

## 5. Почему задача оценки коэффициента нелинейна? · слайд 4

**RU.** Коэффициент входит в знаменатель отображения каждой точки. При его изменении меняются координаты, матрица рассеяния каждой группы и положение подогнанной прямой.

**EN. Why is fitting the coefficient nonlinear?** Each warped point has a denominator involving the unknown coefficient. Changing it alters the points, the scatter matrices, and the fitted lines.

## 6. Зачем применять полный метод наименьших квадратов (TLS)? · слайд 5

**RU.** Расстояние измеряется по перпендикуляру к прямой. Обе координаты учитываются симметрично, и одна мера применима к верхней, левой и правой кромкам.

**EN. Why use TLS?** TLS uses perpendicular residuals without favoring either coordinate axis. This gives a common definition of straightness for the upper, left and right edges.

## 7. Откуда берётся обратное преобразование? · слайд 4

**RU.** Обозначим исходный радиус через $r$, исправленный через $t$. Из $t=r/(1+kr^2)$ получаем $ktr^2-r+t=0$. При ненулевых $k,t$ выбираем корень с минусом перед радикалом. Умножая числитель и знаменатель на сопряжённое выражение, получаем $r=2t/(1+\sqrt{1-4kt^2})$. При $k=0$ эта форма сразу даёт $r=t$, а при $t=0$ получаем $r=0$.

**EN. Where does the analytical inverse come from?** Set the ideal radius equal to the distorted radius divided by one plus the coefficient times radius squared. Rearrange as a quadratic, choose the root continuous at zero distortion, and rationalize it.

## 8. Обратимо ли преобразование? · слайд 4

**RU.** На заданной исходной области непрерывная карта сохраняет направление луча, а исправленный радиус строго возрастает с исходным. Поэтому координаты обратимы на образе этой области. При растровой обработке интерполяция смешивает яркости, а конечная рамка обрезает периферию.

**EN. Is the transformation invertible?** The continuous radial map preserves direction and its radial derivative is positive over the specified source domain. Finite-grid resampling can mix intensities and trim source positions.

## 9. Достаточно ли прямолинейности для точного восстановления координат? · слайд 5

**RU.** Прямая может сместиться вместе с точками, сохранив малую ошибку подгонки. В синтетическом опыте со смещённым центром ошибка прямолинейности составила 0,44 пикселя, а ошибка координат относительно эталона — 6,97 пикселя.

**EN. Do straighter edges mean accurate coordinates?** The TLS residual measures distance to a refitted line. A displaced line can still have a very small residual. The synthetic shifted-center example gives 0.44 pixels of straightness error and 6.97 pixels of coordinate error to ground truth.

## 10. Что даёт кромка, проходящая через центр? · слайд 3

**RU.** Каждая её точка движется вдоль той же прямой. Для точных данных кромка остаётся прямой при любом допустимом коэффициенте, поэтому одна такая кромка не позволяет определить его по изгибу.

**EN. What if a landmark passes through the center?**  All its points remain on that same line, so noiseless straightness supplies no information about the coefficient.

## 11. Почему остаточная ошибка больше слева? · слайд 9

**RU.** На левой кромке видны пятна и разрывы, способные сдвигать максимум градиента. Возможны и отклонения формы самой кромки или оптики от модели. По остаткам нельзя установить единственную причину.

**EN. Why are the left-edge errors larger?**  The edge has staining and interruptions. These can change the apparent gradient peak. Departures of the physical edge or the lens from the assumptions are also plausible explanations.

## 12. Как проверяли перенос на отложенную дату? · слайд 8

**RU.** Подбирали коэффициент по всем кромкам трёх дат, фиксировали его и оценивали прямолинейность на четвёртой. Так поступали с каждой датой при одних и тех же ориентирах и протоколе извлечения.

**EN. How did you validate on unseen dates?**  I fitted the coefficient on all groups from three dates, then scored the fourth date under the resulting map. The selected structures and extraction protocol stay fixed.

## 13. Как совместить полную допустимость выходных пикселей с потерей части кадра? · слайд 8

**RU.** Для допустимости идём от выходного пикселя к источнику. Для покрытия идём от центра исходного пикселя к выходной рамке. Расширение поля координат заполняет рамку, но может вывести за неё точки исходной периферии.

**EN. How can all output pixels be valid while source coverage decreases?**  Validity starts from the output and asks whether it can sample the source. Coverage starts from the source and asks whether each source center maps inside the output. A radial expansion can fill the output and send some source margins past its edge.

## 14. Является ли коэффициент физической константой объектива? · слайд 9

**RU.** Это эффективная оценка для выбранных модели, масштаба, центра и кромок. Для физической калибровки потребовались бы независимые геометрические ориентиры с известными координатами.

**EN. Is the coefficient a physical lens parameter?**  It is an effective coefficient of the chosen model, normalization, center, and landmarks. Physical calibration would use independent geometric reference data.

## 15. Можно ли теперь измерять площадь мха? · слайд 2

**RU.** Исправленный кадр пригоден для дальнейшего анализа в сохранившемся поле зрения. Для площади в физических единицах нужно выделить мох и связать исправленные координаты с геометрией поверхности склона.

**EN. Can this be used to measure physical moss area?**  Within the retained field of view, the corrected images can support a later analysis. Physical area also requires a map from corrected image coordinates to the slope and identification of the moss patches.

## 16. Как работа связана с курсом OPTI 637? · слайд 5

**RU.** Здесь соединяются непрерывно-дискретная модель изображения, линейность по яркости при фиксированной геометрии, собственные значения в TLS и оптимизация в обратной задаче. Синтетика проверяет восстановление известного эталона, а отложенные даты — перенос коррекции на реальные кадры.

**EN. How does this connect to OPTI 637?**  It applies continuous-to-discrete modeling, linearity at fixed geometry, eigenanalysis in total least squares, and bounded optimization for the inverse problem. The synthetic and held-out experiments evaluate distinct aspects of the result.

## 17. Что показывает якобиан коррекции? · слайд 4

**RU.** Для точки $\mathbf x$ положим $r=\lVert\mathbf x\rVert$. Дифференцируя $U_k$, получаем $J=I/(1+kr^2)-2k\mathbf x\mathbf x^T/(1+kr^2)^2$. Для касательного вектора второй член равен нулю. Для радиального он даёт множитель $r^2$ внутри внешнего произведения. Отсюда растяжения $1/(1+kr^2)$ и $(1-kr^2)/(1+kr^2)^2$. При $r\le1$ и $\lvert k\rvert\le1/4$ оба положительны. Положительное радиальное растяжение даёт строгое возрастание исправленного радиуса.

**EN. What does the Jacobian tell you?** For radius $r$, the tangential stretch is $1/(1+kr^2)$ and the radial stretch is $(1-kr^2)/(1+kr^2)^2$. Both are positive on the normalized source disk for $\lvert k\rvert\le1/4$. The map preserves orientation and the radial order of points.

## 18. Как выбирается физическая ветвь обратного отображения? · слайд 4

**RU.** Из $t=r/(1+kr^2)$ следует $ktr^2-r+t=0$. При ненулевых $k,t$ корень с плюсом перед радикалом расходится при $k\to0$. В корне со знаком минус умножаем числитель и знаменатель на $1+\sqrt{1-4kt^2}$. Числитель превращается в $4kt^2$. Сократив на $2kt$, получаем формулу в английском ответе. При $k=0$ она даёт $r=t$.

**EN. Which quadratic root is physical?** Choose the root that stays finite and returns the input when the distortion goes to zero. Rationalization gives $r=2t/(1+\sqrt{1-4kt^2})$ for corrected radius $t$. It also gives $r=0$ at the center.

## 19. Что именно минимизируется на схеме с тремя панелями? · слайд 5

**RU.** Если $d_{ji}$ — ортогональное расстояние точки $i$ до заново подобранной прямой группы $j$, то $Q(k)=\sum_j N_j^{-1}\sum_i d_{ji}(k)^2$. Здесь $N_j$ — число точек в группе. Нормировка даёт каждой группе один вес. Для матрицы рассеяния с делителем $N_j$ средний квадрат — меньшее собственное значение. В учебной схеме одна дата и три группы, в реальном общем расчёте — двенадцать групп.

**EN. What exactly is minimized in the three panels?** For each coefficient, refit the TLS line for every group. Square its perpendicular distances, average within the group, and add the group means. The small plot inside each fitted panel magnifies the top group’s normal offsets.

## 20. Почему при истинном коэффициенте всё ещё есть ошибка яркости? · слайд 6

**RU.** Эталонный коэффициент известен только тому, кто задаёт синтетическое искажение. Растр интерполируется при создании искажённого изображения и при восстановлении. Поэтому даже точная геометрическая карта оставляет различия в яркости. С исходным растром сравниваются одни и те же допустимые центры для всех вариантов.

**EN. Why is the oracle image still imperfect?** The oracle uses the generating coefficient. Both distortion and correction interpolate sampled intensities. Even exact continuous coordinates cannot restore every original sample after two interpolations. The oracle intensity RMSE is 0.01455 on the common mask.

## 21. Почему нужна перспективная привязка после выпрямления кромок? · слайд 9

**RU.** Центральная проекция сохраняет прямолинейность в невырожденном случае. Коэффициент, выбранный по изгибу кромок, не задаёт масштаб на поверхности. Для площади нужны независимые опорные координаты, модель отображения на склон и выделенные участки мха.

**EN. Why does perspective matter if the corrected edges are straight?** Perspective can keep a physical edge straight while changing position, scale and apparent area. Measuring square meters requires independent references on the slope and a map from corrected pixels to surface coordinates.
